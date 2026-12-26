#!/usr/bin/env python3
"""Read a paper that may be translated, and compare a translation with its source.

Reads one JSON request, or a list of up to ten, on standard input and prints JSON. Python standard library
only. The action read looks the paper up in OpenAlex and takes open full text from the National Library of
Medicine's PMC Article Datasets. The action check runs on the device and sends nothing. Nothing is saved.
"""
import json
import sys

if sys.version_info < (3, 10):
    print(json.dumps({"results": [{"error": "These scripts need Python 3.10 or newer. Nothing was looked up."}]}))
    sys.exit(2)

import re  # noqa: E402
import unicodedata  # noqa: E402
import urllib.parse  # noqa: E402
import xml.etree.ElementTree as ElementTree  # noqa: E402
from collections import Counter  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves this folder out.
import web  # noqa: E402
from web import Missing, Problem, take, text, whole  # noqa: E402

WORKS, DATASET = "https://api.openalex.org/works/", "https://pmc-oa-opendata.s3.amazonaws.com/"
PAPER = ("id,doi,ids,display_name,publication_year,type,language,is_retracted,authorships,primary_location,best_oa_location,"
         "abstract_inverted_index")
PAPER_ID = re.compile(r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(?P<doi>10\.[0-9]{4,9}/[^\s?#%]{1,280})"
                      r"|(?:https?://(?:pmc\.ncbi\.nlm\.nih\.gov|(?:www\.)?ncbi\.nlm\.nih\.gov/pmc)/articles/)?(?P<pmcid>PMC[0-9]{1,9})/?"
                      r"|(?:pmid:?\s*|https?://pubmed\.ncbi\.nlm\.nih\.gov/)?(?P<pmid>[0-9]{1,9})/?", re.I)
CREDIT = "Credit the authors, link the paper and the license, and say that the text was translated and by what."
# The Creative Commons licenses that allow a translation to be shared, with what else they ask for.
ALLOWS = {"CC0": "No conditions. Credit the authors anyway.", "CC BY": CREDIT,
          "CC BY-SA": CREDIT + " Share the translation under the same license.",
          "CC BY-NC": CREDIT + " Noncommercial use only.",
          "CC BY-NC-SA": CREDIT + " Noncommercial use only, and share the translation under the same license."}
PART = 12000  # Characters in one part of a full text.


# --- Read a paper -------------------------------------------------------------------
def kind(node):
    return node.tag.rsplit("}", 1)[-1] if isinstance(node.tag, str) else ""


def words(node):
    """The words of an element. Superscripts, subscripts and formulas keep a mark, so that 10² does not become 102."""
    tag = kind(node)
    if tag == "alternatives":  # One formula or picture in several forms.
        latex = next((n for n in node if kind(n) == "tex-math"), None)
        return words(latex if latex is not None else next(iter(node), node)) if len(node) else ""
    if tag in ("tex-math", "annotation"):
        inside = re.sub(r".*\\begin\{document\}|\\end\{document\}.*", "", "".join(node.itertext()), flags=re.S)
        return f"${inside.strip().strip('$').strip()}$"
    if tag in ("graphic", "inline-graphic", "media", "object-id", "permissions"):
        return ""
    parts = [words(child) for child in node]
    if tag == "mfrac" and len(parts) == 2:
        return f"({parts[0]})/({parts[1]})"
    if tag in ("msup", "msub") and len(parts) == 2:
        return parts[0] + ("^" if tag == "msup" else "_") + parts[1]
    if tag == "msqrt":
        return "√(" + "".join(parts) + ")"
    inside = (node.text or "") + "".join(part + (child.tail or "") for part, child in zip(parts, node))
    if tag == "xref" and node.get("ref-type") in ("bibr", "ref") and re.fullmatch(r"\W*\d+\W*", inside):
        return "\ue000" + re.sub(r"\D", "", inside) + "\ue001"  # Two private characters mark a cited number for line().
    if tag in ("sup", "sub") and re.search(r"\w", inside):
        return ("^" if tag == "sup" else "_") + inside.strip()
    return inside


def line(node):
    """The words of an element on one line, with cited numbers in square brackets."""
    found = " ".join(words(node).split())
    return re.sub("\\^?(?:[\\[(]\\s*)?(\ue000\\d+\ue001(?:\\s*[,;\u2013-]?\\s*\ue000\\d+\ue001)*)(?:\\s*[\\])])?",
                  lambda m: "[" + re.sub("\ue001(?=\ue000)", ",", m[1]).replace("\ue000", "").replace("\ue001", "") + "]", found)


def blocks(node):
    """The headings, paragraphs, captions and table rows under an element, in order."""
    for child in node:
        tag = kind(child)
        if tag in ("ref-list", "supplementary-material", "permissions", "alternatives", "graphic", "object-id"):
            continue
        if tag == "tr":
            yield " | ".join(line(cell) for cell in child)
        elif tag not in ("title", "p", "label", "disp-formula", "attrib"):
            yield from blocks(child)
        elif found := line(child):
            yield "## " + found if tag == "title" else found


def article(body):
    """An article's text in parts, with the heading at which each section starts."""
    if b"<!ENTITY" in body[:20000]:
        raise Problem("The full text has a form that this script does not read. Use the link instead.")
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError:
        raise Problem("The full text could not be read. Use the link instead.") from None
    lines = []
    for abstract in root.findall("front/article-meta/abstract"):
        found = list(blocks(abstract))
        lines += found if found and found[0].startswith("## ") else ["## Abstract", *found]
    for name in "body", "back", "floats-group":
        part = root.find(name)
        lines += blocks(part) if part is not None else []
    parts, sections, headings = [[]], [], []
    for one in lines:
        if one.startswith("## "):
            headings.append(one)
            continue
        if parts[-1] and sum(map(len, [*parts[-1], *headings, one])) > PART:
            parts.append([])
        sections += [{"part": len(parts), "heading": h[3:]} for h in headings]
        parts[-1] += [*headings, one]
        headings = []
    return ["\n\n".join(p) for p in parts], sections, len(root.findall(".//ref-list/ref"))


def dataset(pmcid):
    """The versions of an article in the open dataset. A higher number does not mean a better one."""
    listed = web.read(DATASET + "?" + urllib.parse.urlencode({"list-type": 2, "max-keys": 1000, "prefix": pmcid + "."})).decode("utf-8", "replace")
    versions = sorted(set(re.findall(rf"<Key>({pmcid}\.\d+)/\1\.json</Key>", listed)))[:4]
    found = [dict(web.read_json(f"{DATASET}{v}/{v}.json"), prefix=v) for v in versions]
    return sorted(found, key=lambda v: (v.get("license_code") not in ALLOWS, bool(v.get("is_manuscript"))))


def abstract_of(work):
    places = [(place, word) for word, found in (work.get("abstract_inverted_index") or {}).items() for place in found]
    return " ".join(word for _, word in sorted(places))


def read(request):
    take(request, ("id",), ("part",))
    given = PAPER_ID.fullmatch(text(request["id"], "id"))
    if not given:
        raise Problem("Give one DOI, PubMed ID or PMC number, or its link.")
    part = whole(request.get("part", 1), "part", 1, 1000)
    name, value = next((k, v) for k, v in given.groupdict().items() if v)
    try:
        work = web.read_json(WORKS + name + ":" + urllib.parse.quote(value.upper() if name == "pmcid" else value, safe="/:;()"), select=PAPER)
    except Missing:
        if name != "pmcid":
            raise Problem("OpenAlex has no record with this ID. Check it for a typing mistake.") from None
        work = {}
    ids, open_copy = work.get("ids") or {}, work.get("best_oa_location") or {}
    number = value.upper() if name == "pmcid" else "PMC" + str(ids.get("pmcid")).rsplit("/", 1)[-1].upper().removeprefix("PMC") if ids.get("pmcid") else None
    doi = str(work.get("doi") or "").removeprefix("https://doi.org/")
    versions = dataset(number) if number else []
    # One wrong link between two indexes must not bring in another paper's text.
    chosen = next((v for v in versions if not doi or not v.get("doi") or v["doi"].casefold() == doi.casefold()), None)
    if not work and not chosen:
        raise Problem("No open record of this article was found. Check the number for a typing mistake.")
    code = (chosen or {}).get("license_code") or ""
    listed = str(open_copy.get("license") or "").upper().replace("CC-", "CC ")
    authors = [a["author"]["display_name"] for a in work.get("authorships") or ()]
    where = (work.get("primary_location") or {}).get("source") or {}
    result = {
        "title": work.get("display_name") or chosen["title"], "authors": authors[:10], "authorCount": len(authors) or None,
        "year": work.get("publication_year"), "publishedIn": where.get("display_name") or (chosen or {}).get("citation"),
        "doi": doi or (chosen or {}).get("doi"), "pubmedId": str(ids.get("pmid") or "").rsplit("/", 1)[-1] or (chosen or {}).get("pmid"),
        "pmcId": number, "type": work.get("type"), "language": work.get("language"),
        "retracted": bool(work.get("is_retracted") or (chosen or {}).get("is_retracted")), "license": code or listed or None,
        "source": work.get("doi") or f"https://pmc.ncbi.nlm.nih.gov/articles/{number}/"}
    if code in ALLOWS:
        answer, why = "yes", ALLOWS[code] + " Check figures and passages credited to someone else."
    elif "ND" in (code or listed):
        answer, why = "no", "This license does not allow a translation to be shared. Give a labeled summary and the link."
    elif code == "TDM":
        answer, why = "no", "This author manuscript is open for text mining, not for translation. Give a labeled summary and the link."
    elif listed in ALLOWS:
        answer, why = "check", "OpenAlex lists this license for the open copy. Confirm it on that page before you translate. " + ALLOWS[listed]
    else:
        answer, why = "unclear", "No license that allows a translation was found. Give a labeled summary and the link."
    result |= {"mayTranslate": answer, "conditions": why}
    if chosen and code in ALLOWS:
        parts, sections, references = article(web.read(f"{DATASET}{chosen['prefix']}/{chosen['prefix']}.xml"))
        if part > len(parts):
            raise Problem(f"This paper has {len(parts)} parts.")
        return result | {"text": "full text", "part": part, "parts": len(parts), "sections": sections, "content": parts[part - 1],
                         "leftOut": f"{references} references, pictures and supplementary files",
                         "textFrom": "U.S. National Library of Medicine, PMC Article Datasets, " + DATASET + chosen["prefix"] + "/"}
    abstract = abstract_of(work)
    return result | {"text": "abstract" if abstract else "none", "content": abstract or None, "openCopy": open_copy.get("landing_page_url"),
                     "leftOut": "The full text"}


# --- Check a translation ------------------------------------------------------------
NUMBER = r"\d{1,3}(?:[ '’]\d{3})+(?:[.,]\d+)?(?!\d)|\d+(?:[.,]\d+)*|(?<!\d)\.\d+"
CLOSE = NUMBER.replace(r"[ '’]", "['’]")  # The same, where a space never joins two numbers.
# A letter or digit, except in Chinese, Japanese, Thai and Lao, which put no space before a number.
LETTER = r"[^\W\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff]"
SIGN = rf"(?:(?<!{LETTER})(?<![)\].,])-)?"
COMPARED = r"<=|>=|[<>≤≥=±≈~]"
IDENTIFIER = re.compile(rf"https?://[!-~]+|(?<!{LETTER})(?:10\.\d{{4,9}}/[!-~]+|(?:[A-Z]{{2,7}}\d{{4,}}(?:\.\d+)?|rs\d{{3,}})(?!{LETTER}))")
FORMULA = re.compile(r"\$[^$]+\$")
CITED = re.compile(r"\[(\s*\d{1,3}(?:\s*[-,;]\s*\d{1,3})*\s*)\]")
UNITS = ("kg|mg|μg|ng|pg|g|mL|μL|nL|dL|L|km|cm|mm|μm|nm|m|ms|μs|ns|s|min|h|kHz|MHz|GHz|Hz|°C|°F|K|kPa|MPa|GPa|Pa|mmHg|mmol|μmol|nmol|pmol|"
         "mol|mM|μM|nM|pM|M|kDa|Da|bp|kb|Mb|kW|MW|W|mV|kV|V|mA|A|kJ|J|keV|MeV|GeV|TeV|eV|IU|kcal|ppm|ppb|rpm|dB|%|‰")
UNIT = re.compile(rf"(?<=\d) ?({UNITS})(?!{LETTER}|°)")


def plain(value):
    """The same text with Western digits and signs, so that only real differences count."""
    value = re.sub("[⁰¹²³⁴-⁹⁺⁻]+", lambda m: "^" + m[0], value)
    value = re.sub("[₀-₉₊₋]+", lambda m: "_" + m[0], value)
    value = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in unicodedata.normalize("NFKC", value))
    value = value.translate({0x66B: ".", 0x66C: ",", 0x66A: "%", 0x2212: "-", 0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-",
                             0x3001: ",", 0xB5: "μ", 0x2032: "'", **dict.fromkeys((0x200E, 0x200F, 0x2066, 0x2067, 0x2068, 0x2069, 0x61C))})
    return re.sub(r"(?<=\d)-(?=\d)", " - ", value)  # A range, not a minus sign.


@lru_cache(maxsize=None)
def meanings(number):
    """What a number can stand for. In 1,234 the comma marks thousands in English and decimals in Spanish."""
    sign, digits = ("-", number[1:]) if number.startswith("-") else ("", number)
    digits = re.sub(r"[ '’]", "", digits)
    digits = "0" + digits if digits.startswith(".") else digits
    found = set()
    if re.fullmatch(r"\d+(?:[.,]\d+)?", digits):
        found.add(sign + digits.replace(",", "."))
    grouped = re.fullmatch(r"(\d{1,3}(?:([.,])\d{3})(?:\2\d{3})*)(?:(?!\2)[.,](\d+))?", digits)
    if grouped:
        found.add(sign + re.sub(r"[.,]", "", grouped[1]) + ("." + grouped[3] if grouped[3] else ""))
    return found or {sign + digits}


def unmatched(source, draft, same):
    """What is left of two lists after taking out the pairs that are the same."""
    rest, missing = list(draft), []
    for one in source:
        pair = next((other for other in rest if same(one, other)), None)
        rest.remove(pair) if pair is not None else missing.append(one)
    return missing, rest


def numbers(value, joined):
    """Each number with the sign of comparison before it and the words around it."""
    return [(m[1] or "", m[2], " ".join(value[max(0, m.start() - 40):m.end() + 30].split()))
            for m in re.finditer(rf"(?:({COMPARED})\s*)?({SIGN}(?:{NUMBER if joined else CLOSE}))", value)]


def check(request):
    take(request, ("source", "draft"), ("glossary",))
    source, draft = request["source"], request["draft"]
    if not all(isinstance(v, str) and v.strip() and len(v) <= 60000 for v in (source, draft)):
        raise Problem("source and draft are texts of up to 60,000 characters. Check one part at a time.")
    glossary = request.get("glossary") or {}
    if not isinstance(glossary, dict) or not all(isinstance(v, str) and k.strip() and v.strip() for k, v in glossary.items()):
        raise Problem("glossary is an object that gives the translation of each term.")
    issues, compared = [], {}

    def report(code, severity, message, **details):
        issues.append({"code": code, "severity": severity, "message": message, **details})
    paragraphs = [len([p for p in re.split(r"\n\s*\n", v) if p.strip()]) for v in (source, draft)]
    if paragraphs[0] != paragraphs[1]:
        report("paragraphs", "check", f"The source has {paragraphs[0]} paragraphs and the draft has {paragraphs[1]}. Look for a missing one.")
    texts = [plain(source), plain(draft)]
    for code, pattern, what in ("formula", FORMULA, "formula"), ("identifier", IDENTIFIER, "identifier or link"):
        kept = [[re.sub(r"\s+", "", m).rstrip(".,;:)،。") for m in pattern.findall(v)] for v in texts]
        texts = [pattern.sub(" ", v) for v in texts]
        compared[code + "s"] = len(kept[0])
        missing, extra = unmatched(*kept, str.__eq__)
        for one in missing:
            report(code, "error", f"The draft does not have this {what} in the same form.", source=one)
        for one in extra:
            report(code, "check", f"This {what} is only in the draft.", draft=one)
    cited = []
    for value in texts:
        found = Counter()
        for group in CITED.findall(value):
            for piece in re.split("[,;]", group):
                first, *last = (int(n) for n in piece.split("-"))
                found.update(range(first, last[0] + 1) if last and first <= last[0] < first + 100 else [first, *last])
        cited.append(found)
    texts = [CITED.sub(" ", v) for v in texts]
    compared["citations"] = sum(cited[0].values())
    for one in (cited[0] - cited[1]).elements():
        report("citation", "error", "The draft does not cite this reference as often as the source.", source=f"[{one}]")
    for one in (cited[1] - cited[0]).elements():
        report("citation", "check", "The draft cites this reference more often than the source.", draft=f"[{one}]")

    def differences(joined):  # A space can group digits or part two numbers. The closer reading wins.
        return unmatched(numbers(texts[0], joined[0]), numbers(texts[1], joined[1]), lambda a, b: bool(meanings(a[1]) & meanings(b[1])))
    missing, extra = min((differences((a, b)) for a in (True, False) for b in (True, False)), key=lambda pair: len(pair[0]) + len(pair[1]))
    compared["numbers"] = len(numbers(texts[0], True))
    for _, one, around in missing:
        report("number", "error", "The draft does not have this number.", number=one, source=around)
    for _, one, around in extra:
        report("number", "check", "This number is only in the draft. A number that was a word in the source is fine.", number=one, draft=around)
    signs = [[pair for pair in numbers(v, True) if pair[0]] for v in texts]
    compared["comparisons"] = len(signs[0])
    alike = {"<=": "≤", ">=": "≥", "~": "≈"}
    missing, extra = unmatched(*signs, lambda a, b: alike.get(a[0], a[0]) == alike.get(b[0], b[0]) and bool(meanings(a[1]) & meanings(b[1])))
    for sign, one, around in missing:
        changed = any(meanings(one) & meanings(other) for _, other, _ in extra)
        report("comparison", "error" if changed else "check", "The sign before this number has changed." if changed else
               "The sign before this number is not in the draft. Words that say the same are fine.", number=sign + one, source=around)
    units = [Counter(UNIT.findall(v)) for v in texts]
    compared["units"] = sum(units[0].values())
    for unit in units[0].keys() | units[1].keys():
        if units[0][unit] != units[1][unit]:
            report("unit", "check", f"{unit} follows a number {units[0][unit]} times in the source and {units[1][unit]} times in the draft. "
                   "A unit written in the other language is fine if it means the same.")
    known = {k: v for k, v in glossary.items() if k.casefold() in source.casefold()}
    compared["glossaryTerms"] = len(known)
    for term, translation in known.items():
        if translation.casefold() not in draft.casefold():
            report("glossary", "check", "The draft does not use the agreed translation.", source=term, draft=translation)
    return {"passed": not any(i["severity"] == "error" for i in issues), "compared": compared, "issueCount": len(issues), "issues": issues[:50],
            "note": "This compares form only. Read each claim against its source for meaning."}


if __name__ == "__main__":
    sys.exit(web.main({"read": read, "check": check}))
