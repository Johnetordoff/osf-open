"""Compare the planned and the reported wording of one study. Reads no file and sends nothing.

It finds labelled statements in English text and takes exact field values in any language. Check first that both sides
describe the same study. engine.mjs does the same work in the browser, and a test compares the two.
"""
import re
import unicodedata

FIELDS = ("primary", "secondary", "sample", "analysis")
# What a browser counts as a space.
WHITE = "\t\n\v\f\r \xa0\u1680" + "".join(map(chr, range(0x2000, 0x200B))) + "\u2028\u2029\u202f\u205f\u3000\ufeff"


def regex(pattern):
    """Letters, digits and word edges are ASCII, as in the browser. \\s is any space, and \\Z the end of the text."""
    return re.compile(pattern.replace(r"\s", f"[{WHITE}]"), re.A | re.I)


EMPTY = regex(r"(?:n/?a|nr|unknown|none reported|unavailable|not (?:reported|stated|specified|available|provided)|[-–—.]+)\.?")
# An outcome needs a label. A result in an abstract has no implied priority.
LABEL = regex(r"\b(primary|secondary)(?:\s+(?:efficacy\s+|safety\s+)?(?:outcomes?|end[ -]?points?|measures?)(?: measures?)?"
              r"(?:\s+#?\d{1,2})?\s*(?:[:=–—-]|\b(?:is|are|was|were|will be|included?|includes|consisted of)\b(?: defined as)?)"
              r"|\s*[:=])\s*")
HEADING = regex(r"\b(?:sample size|analysis(?: plan)?|statistical analysis)\s*[:=]")
NOT_HEADING = regex(r"\b(?:unit|level|type|basis|sample) of \Z")
SENTENCE = regex(r"[\r\n;]+|[.!?](?=\s|\Z)")
JOINED = regex(r",? (?:and|while|whereas|with)(?: the| our)?\Z|,\Z")
MODEL = regex(r"(?:(?:our|the|planned|reported) )?(?:statistical analys(?:is|es)(?: plan)?|analysis(?: plan| method)?"
              r"|statistical methods?|model)\s*[:=–—]\s*")
METHODS = regex(r"\b(?:[am]?(?:anova|ancova)|(?:weighted|ordinary|generalized) least squares"
                r"|(?:logistic|linear|poisson|negative binomial|ordinal|cox|multiple|bayesian) regression"
                r"|cox proportional hazards|(?:mixed[ -]effects?|mixed|linear|generalized linear) models?|t[ -]?tests?"
                r"|chi[ -]?square(?:d)?|mann[ -]whitney|wilcoxon|fisher['’]s exact|kaplan[ -]meier|pearson correlation"
                r"|spearman correlation|OLS|WLS)\b")
NUMBERS = regex(r"\b(?:n\s*(?:=|:|[<>≤≥])|(?:sample(?: size)?|cohort|panel) (?:of|was|is|size[:=]?)|sample size\s*[:=]"
                r"|(?:recruit|enroll|enrol|include|analy[sz]|randomi[sz])(?:l?ed|d)?\s+)\s*\d"
                r"|\b\d[\d,.]*\s*(?:participants?|subjects?|patients?|adults?|children|people|volunteers?|students?"
                r"|respondents?|articles?|journals?|records?|observations?|trials?|samples?|cases?|studies|schools?|sites?"
                r"|families|households?|individuals?)\b")
# Who or what a number counts. The last group must name the same thing on both sides.
GROUPS = tuple(map(regex, (
    r"\b(?:articles?|papers?)\b", r"\b(?:participants?|subjects?|people|individuals?)\b",
    r"\b(?:enrolled|recruited|randomi[sz]ed)\b", r"\b(?:analy[sz]ed|completers?)\b",
    r"\b(?:children|adults?|men|women|patients?|volunteers?|students?|respondents?|journals?|records?|observations?|trials?"
    r"|samples|cases?|studies|schools?|sites?|families|households?|controls?|animals?|mice|clusters?)\b")))
# Words and signs that make a number more or less than one exact total.
INEXACT = regex(r"[<>≤≥±≈~%+/]|\d\s*[-–—−]|[-−]\s*\d|\b(?:or|between|to\s+\d|per|each|either|arm|group|approximately|approx"
                r"|about|around|roughly|up to|at (?:least|most)|over|under|minimum|maximum|fewer|less|more|estimate[ds]?"
                r"|attrition|excluded|lost|dropped|dropouts?|range|subset|only|million|thousand|billion)\b"
                r"|\b(?:pilot|subgroup|exclusions?|attrition|completers? only|no|not|nearly|additional|extra|planned instead"
                r"|percent|controls?|declined|withdrew|refused|invited|ineligible|registered previously)\b")
DIGITS = regex(r"\d[\d,.]*")
TOTAL = regex(r"[1-9]\d{0,11}|[1-9]\d{0,2}(?:,\d{3}){1,3}")
AFTER_TOTAL = regex(r"[. ,)]*|\s+(?:total|overall)[.]?")
HEDGED = regex(r"\b(?:not|no|neither|instead|except|without|or|sensitivity|exploratory|alternative|never)\b")


def trim(text):
    return text.strip(WHITE)


def tidy(text):
    return trim(re.sub(f"[{WHITE}]+", " ", text))


def same(text):
    """Wording without its capitals, its last full stop and the spaces around it."""
    return trim(re.sub(r"[.。]\Z", "", unicodedata.normalize("NFC", text).lower()))


def is_count(value):
    """A whole number, also when the file writes it as 120.0."""
    return (type(value) is int or type(value) is float and value.is_integer()) and abs(value) < 2 ** 53


def value(side, key):
    raw = side.get(key) if isinstance(side, dict) else None
    if key == "sample" and is_count(raw):
        return str(int(raw))
    text = trim(raw) if isinstance(raw, str) else ""
    return "" if EMPTY.fullmatch(text) else text


def extract(text):
    """Labelled outcomes, methods and counts, one list for each field."""
    found = {field: [] for field in FIELDS}
    # A label starts a new statement, even in the middle of a paragraph.
    text = LABEL.sub(lambda m: "\n" + m[0], text)
    text = HEADING.sub(lambda m: ("" if NOT_HEADING.search(m.string[max(0, m.start() - 20):m.start()]) else "\n") + m[0], text)
    for line in filter(None, map(tidy, SENTENCE.split(text))):
        label, model = LABEL.search(line), MODEL.match(line)
        if label:
            outcome = trim(JOINED.sub("", line[label.end():], count=1))
            if outcome and not EMPTY.fullmatch(outcome):
                found[label[1].lower()].append(outcome)
        if model or METHODS.search(line):
            method = line[model.end():] if model else line
            if method and not EMPTY.fullmatch(method):
                found["analysis"].append(method)
        if NUMBERS.search(line):
            found["sample"].append(line)
    return found


def parse(side):
    text = value(side, "text")
    excerpts, data = extract(text[:100000]), {}
    for field in FIELDS:
        exact, raw = value(side, field), side.get(field) if isinstance(side, dict) else None
        auto = not exact and not (isinstance(raw, str) and trim(raw))
        found = list(dict.fromkeys(excerpts[field])) if auto else [exact]
        wording = tidy(" • ".join(found))
        cut = len(wording) > 700 or auto and len(text) > 100000
        wording = wording[:700] + "…" if len(wording) > 700 else wording
        data[field] = {"text": wording, "auto": auto, "cut": cut or wording.endswith(("…", "...")), "multiple": len(found) > 1}
    return data


def total(text):
    """One exact total and what it counts, or None."""
    digits = DIGITS.findall(text)
    if INEXACT.search(text) or len(digits) != 1:
        return None
    number = re.sub(r"[,.]\Z", "", digits[0])
    rest = text[text.index(number) + len(number):]
    if not TOTAL.fullmatch(number) or rest[:1].isalpha():
        return None
    words = [group.search(text) for group in GROUPS]
    unit = [bool(word) for word in words[:-1]] + [re.sub(r"s\Z", "", words[-1][0].lower()) if words[-1] else None]
    if not any(unit) and not AFTER_TOTAL.fullmatch(rest):
        return None
    return int(number.replace(",", "")), unit


def compare_samples(plan, report):
    planned, reported = total(plan["text"]), total(report["text"])
    if not planned or not reported or plan["multiple"] or report["multiple"]:
        return "uncertain", "Check ranges, qualifiers and denominators. Enter one exact total per side for a delta."
    x, y = planned[1], reported[1]
    if x[4] != y[4] or x[0] != y[0] or x[2] and y[3] or x[3] and y[2] or x[0] and (x[1] or y[1]):
        return "uncertain", "Check whether these counts refer to the same population, study stage and unit."
    delta = reported[0] - planned[0]
    return ("different" if delta else "match",
            f"Reported minus planned = {'+' if delta > 0 else ''}{delta}. "
            "Verify recruitment, exclusions and analysis populations before interpreting counts.")


def compare_field(field, plan, report):
    a, b = plan[field], report[field]
    if a["cut"] or b["cut"]:
        return "uncertain", "Evidence was shortened. Review the original text."
    if field in ("primary", "secondary") and a["text"] and same(a["text"]) != same(b["text"]):
        other = "secondary" if field == "primary" else "primary"
        if not a["multiple"] and not report[other]["cut"] and same(a["text"]) == same(report[other]["text"]):
            return "different", (f"Possible priority change. The planned {field} wording appears as a reported {other} outcome. "
                                 "Verify the full outcome list.")
    if not a["text"] or not b["text"]:
        where = "the report" if a["text"] else "the plan" if b["text"] else "both records"
        return "missing", f"Insufficient evidence in {where}. Check the original records."
    if field == "sample":
        return compare_samples(a, b)
    if a["multiple"] or b["multiple"]:
        return "uncertain", "Several excerpts found. Compare the full lists and time points manually."
    if same(a["text"]) == same(b["text"]):
        return "match", "Wording matches after case, spacing and punctuation normalization. Check context."
    if field == "analysis":
        if HEDGED.search(a["text"] + " " + b["text"]):
            return "uncertain", "Check negation, alternatives and the role of each analysis."
        x, y = METHODS.findall(a["text"]), METHODS.findall(b["text"])
        if len(x) == len(y) == 1 and same(x[0]) != same(y[0]):
            return "different", "Method labels differ. Check model specification, adjustments and amendments."
        if a["auto"] or b["auto"] or len(x) > 1 or len(y) > 1:
            return "uncertain", "Compare the analysis wording, including model assumptions and adjustments."
        return "different", "Analysis wording differs. Check model terms and adjustments."
    return "different", "Outcome wording differs. Check the measure, definition, timing and possible synonyms."


def compare(plan=None, report=None):
    """One row for each field: the planned and the reported wording, a status and what to check."""
    a, b = parse(plan), parse(report)
    rows = []
    for field in FIELDS:
        status, note = compare_field(field, a, b)
        rows.append({"key": field, "planned": a[field]["text"], "reported": b[field]["text"], "status": status, "note": note})
    return rows
