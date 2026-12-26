"""Turn reviewed cases into an HTML or JSON report. Only named fields are written, never a whole case or a source's reply.

report.mjs does the same work in the browser, and a test compares the two.
"""
import json
from datetime import datetime, timezone
from html import escape

from screening import regex

VERSION = "0.3.3"
SCOPE = ("Screening compares cited excerpts and identifiers. Check the original methods, amendments and outcomes. Posting dates "
         "cannot establish when data collection began. A match does not establish adherence. A difference does not establish "
         "misconduct.")
PRIVACY = "This file can contain private excerpts. Review and redact it before sharing."
FIELDS = {"primary": "Primary outcomes", "secondary": "Secondary outcomes", "sample": "Sample size",
          "analysis": "Statistical analysis"}
STATES = {"reviewed": "Screened", "blocked": "Review blocked", "error": "Review failed", "different": "Difference to review",
          "uncertain": "Check manually", "missing": "Insufficient evidence", "match": "Match"}
SECRET = regex(r"\b(?:bearer\s+[^\t-\r ]|(?:view[_-]?only|(?:access|refresh|id)[_-]?token|password|client_secret|api[_-]?key"
               r"|x-amz-signature|authorization)\s*[:=])")
CONTROLS = dict.fromkeys([*range(9), 11, *range(12, 32), 127, *range(0x202A, 0x202F), *range(0x2066, 0x206A)])
LINK = regex(r"https://(?:osf\.io/(?:(?:preprints|registries)/[a-z0-9_-]+/|registrations/)?[a-z0-9]{5,12}(?:_v[1-9]\d{0,5})?/?"
             r"|zenodo\.org/records/[1-9]\d{0,14}|api\.figshare\.com/v2/articles/[1-9]\d{0,14}(?:/versions/[1-9]\d{0,5})?"
             r"|doi\.org/10\.\d{4,9}/[a-z0-9._;()+/-]{1,210})")
STYLE = """*{box-sizing:border-box}body{max-width:58rem;margin:auto;padding:3vw;font:1rem/1.5 Arial,sans-serif;color:#20342f;overflow-wrap:anywhere}
h1,h2,h3{line-height:1.2;margin:.8em 0 .35em;break-after:avoid}h1,h2{font-family:Georgia,serif}h2{padding-top:.8em;border-top:2px solid #175c43}h3{font-size:1.1em}
a,strong,h3,header{color:#175c43}p{margin:.4em 0}small,footer{display:block;color:#40544e}img{vertical-align:middle}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1em;margin:.6em 0 1em}
dl div{border-inline-start:.22em solid #bfc8cb;padding-inline-start:.8em}dt{font-weight:bold}dd{margin:0}
section,footer{margin-top:1em}footer{border-top:1px solid #bfc8cb;padding-top:1em}
@media print{body{font-size:10pt;padding:0}section,dl div{break-inside:avoid}article+article{break-before:page}a{color:inherit}}"""


def text(value):
    """A value as plain text, without control characters or anything that looks like a password."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return ""
    value = str(value)
    return "[Sensitive value omitted]" if SECRET.search(value) else value.translate(CONTROLS)


def link(value):
    """A record's address at a known source, or an empty string."""
    known = isinstance(value, str) and LINK.fullmatch(value)
    return value if known and "//" not in value[8:] and not {".", ".."} & set(value.split("/")) else ""


def pick(item, names):
    return {name: text(item[name]) for name in names.split() if item.get(name) is not None}


def source(record):
    if not record:
        return None
    kept = pick(record, "title id kind version source doi preprint_doi article_doi date_registered date_published")
    kept |= {"url": link(record.get("url")), "truncated": bool(record.get("truncated")), "withdrawn": bool(record.get("withdrawn"))}
    if isinstance(record.get("related"), list):
        kept["related"] = [text(value) for value in record["related"]]
    return kept


def pair(found):
    if not found:
        return None
    days = found.get("publication_minus_registration_days")
    return {**pick(found, "link_status chronology_status"), "registration": source(found.get("registration")),
            "preprint": source(found.get("preprint")),
            "publication_minus_registration_days": days if found.get("link_status") == "explicit" and type(days) is int else None,
            "evidence_gaps": [text(gap) for gap in found.get("evidence_gaps") or ()]}


def export(results):
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return {"schema": "study-ledger/review/1", "version": VERSION, "generatedAt": now, "scope": SCOPE, "privacy": PRIVACY,
            "results": [{**pick(r, "label status note"), "pair": pair(r.get("pair")),
                         "comparisons": [pick(c, "key planned reported status note planSource reportSource")
                                         for c in r.get("comparisons") or ()],
                         "finders": [{**pick(f, "ref status note"), "record": source(f.get("record"))}
                                     for f in r.get("finders") or ()]} for r in results]}


def to_json(results):
    return json.dumps(export(results), indent=2, ensure_ascii=False)


def mark(value):
    """Text that keeps its own reading direction."""
    return f'<bdi dir="auto">{quoted(value)}</bdi>'


def quoted(value):
    return escape(value).replace("&#x27;", "&#39;")


def state(value):
    return f"<strong>{quoted(STATES.get(value, value))}</strong>"


def cite(record, role):
    if not record:
        return ""
    get = record.get
    details = (get("id"), get("date_registered") or get("date_published"), get("version") and "Version " + record["version"],
               get("preprint_doi") or get("doi"), get("article_doi") and "Article DOI " + record["article_doi"],
               record["truncated"] and "Shortened record", record["withdrawn"] and "Withdrawn")
    address = quoted(record["url"])
    shown = f'<br><a rel="noreferrer" href="{address}">{address}</a>' if address else ""
    related = f'<small>Related identifiers · {" · ".join(map(mark, record["related"]))}</small>' if get("related") else ""
    return (f'<section><b>{mark(role)}</b> · {" · ".join(mark(d) for d in details if d)}\n'
            f'      <p>{mark(get("title", ""))}{shown}</p>\n      {related}</section>')


def records(found):
    if not found:
        return ""
    days = found["publication_minus_registration_days"]
    gap = "" if days is None else f" · Preprint date minus registration date = {days} calendar days"
    return (f'<h3>OSF records</h3>\n      {cite(found["registration"], "Registration")}{cite(found["preprint"], "Preprint")}\n'
            f'      <p>Registration link · {mark(found.get("link_status", ""))}{gap}</p>\n'
            f'      {"".join(f"<p>{mark(gap)}</p>" for gap in found["evidence_gaps"])}')


def excerpt(label, wording, where):
    return f'<div><dt>{label}</dt><dd>{mark(wording or "No excerpt")}<small>{mark(where or "Location unavailable")}</small></dd></div>'


def comparison(row):
    get = row.get
    return (f'<section><h3>{mark(FIELDS.get(get("key"), get("key", "")))}</h3>\n'
            f'        <p>{state(get("status", ""))} · {mark(get("note", ""))}</p>'
            f'<dl>{excerpt("Planned", get("planned"), get("planSource"))}\n'
            f'        {excerpt("Reported", get("reported"), get("reportSource"))}</dl></section>')


def check(row):
    record = row["record"]
    return (f'<section><p>{mark(row.get("ref", ""))} · {state(row.get("status", ""))} · {mark(row.get("note", ""))}</p>'
            f'{cite(record, record and record.get("source", ""))}</section>')


def study(number, row):
    return (f'<article><h2>{number}. {mark(row.get("label") or "Study")}</h2>\n'
            f'      <p>{state(row.get("status", ""))} · {mark(row.get("note", ""))}</p>{records(row["pair"])}\n'
            f'      {"".join(map(comparison, row["comparisons"]))}\n'
            f'      {"<h3>Finder checks</h3>" if row["finders"] else ""}\n'
            f'      {"".join(map(check, row["finders"]))}</article>')


def to_html(results):
    data = export(results)
    counts = " · ".join(f'{state(s)} {sum(r.get("status") == s for r in data["results"])}' for s in ("reviewed", "blocked", "error"))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<title>Research integrity report · Study Ledger</title><style>
{STYLE}
</style></head><body><header> <b>Study Ledger</b> · v{data["version"]} · {data["generatedAt"]}</header>
<main><h1>Research integrity report</h1>
<p>{counts}</p>
<p>{SCOPE}</p><p><b>{PRIVACY}</b></p>{"".join(study(n, r) for n, r in enumerate(data["results"], 1))}</main>
<footer>We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative.
<a href="https://openscholarshipframework.org/about/">About the Open Scholarship Framework</a></footer></body></html>"""
