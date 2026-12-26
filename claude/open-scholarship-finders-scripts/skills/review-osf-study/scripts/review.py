#!/usr/bin/env python3
"""Compare study plans with reports for 1 to 50 cases and print an HTML or JSON report.

python3 review.py cases.json [--html|--json] > report.html

Needs Python 3.10 or newer. Excerpts stay on this device. Only public record IDs are sent. runner.mjs does the same work in
the browser, and a test compares the two.
"""
import json
import re
import sys
from pathlib import Path

import osf_api
import records
import report
from screening import FIELDS, is_count, regex, tidy, trim
from screening import compare as compare_wording

REGISTRATION, PREPRINT = re.compile("[a-z0-9]{5,12}"), re.compile("[a-z0-9]{5,12}_v[1-9][0-9]{0,5}")
REFERENCE = regex(r"(?:zenodo|figshare):[1-9][0-9]{0,14}(?:\.v[1-9]\d{0,5})?"
                  r"|(?:(?:dataverse|crossref|datacite|doi):|https://doi\.org/)?10\.\d{4,9}/[a-z0-9._;()+/-]{1,210}")
DOI = regex(r"(?:https://doi\.org/)?10\.\d{4,9}/[a-z0-9._;()+/-]{1,210}")


def string(value, maximum=320):
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > maximum:
        raise ValueError("Unexpected field type or length.")
    return trim(value)


def evidence(value):
    """What a case says about the plan or the report."""
    if not isinstance(value, dict):
        raise ValueError("Expected an evidence object.")
    side = {"source": string(value.get("source")), "text": string(value.get("text"), 75000)}
    for field in FIELDS:
        raw = value.get(field)
        side[field] = string(str(int(raw)) if field == "sample" and is_count(raw) else raw, 4000)
    return side


def normalize(row):
    """One case with every field checked, or ValueError with what to correct."""
    row = row if isinstance(row, dict) else {}
    registration, preprint = string(row.get("registration")).lower(), string(row.get("preprint")).lower()
    if (registration or preprint) and not (REGISTRATION.fullmatch(registration) and PREPRINT.fullmatch(preprint)):
        raise ValueError("Supply both public IDs, including a preprint version, or leave both blank.")
    refs = [] if row.get("finders") is None else row["finders"]
    if not isinstance(refs, list) or len(refs) > 5:
        raise ValueError("Use up to five repository references per row.")
    refs = list(dict.fromkeys(map(string, refs)))
    if not all(map(REFERENCE.fullmatch, refs)):
        raise ValueError("Use public Finder IDs or DOI references only.")
    if row.get("doi") and not DOI.fullmatch(string(row["doi"])):
        raise ValueError("Check the reference DOI.")
    plan, reported = evidence(row.get("plan", {})), evidence(row.get("report", {}))
    if not registration and not refs and not any(side[k] for side in (plan, reported) for k in ("text", *FIELDS)):
        raise ValueError("Enter two excerpts, an OSF pair or a Finder reference.")
    return {"label": string(row.get("label"), 150), "registration": registration, "preprint": preprint, "plan": plan,
            "report": reported, "finders": refs, "doi": string(row.get("doi"))}


class Side:
    """The supplied wording, then the public record's own, with the place that each excerpt came from."""

    def __init__(self, side, record, planned):
        entries = [("Registration description" if planned else "Preprint abstract", (record or {}).get("description"))]
        if planned:
            entries += [("Registration field " + k, v) for k, v in ((record or {}).get("registration_responses") or {}).items()]
        self.entries = [(name, wording) for name, wording in entries if isinstance(wording, str) and trim(wording)]
        self.supplied, self.record, self.planned = side, record, planned
        self.side = {**side, "text": side["text"] or "\n".join(wording for _, wording in self.entries)}

    def cite(self, field, wording):
        if self.supplied[field] or self.supplied["text"]:
            return (self.supplied["source"] or ("Supplied plan" if self.planned else "Supplied report")) + " (supplied)"
        if not self.record:
            return "No source supplied"
        found = [name for name, entry in self.entries if wording and tidy(wording).lower() in tidy(entry).lower()]
        return (", ".join(found) or ("Registration excerpt" if self.planned else "Preprint abstract")) + " · " + self.record["id"]


def compare_sources(plan, reported, registration, preprint):
    left, right = Side(plan, registration, True), Side(reported, preprint, False)
    return [{**row, "planSource": left.cite(row["key"], row["planned"]), "reportSource": right.cite(row["key"], row["reported"])}
            for row in compare_wording(left.side, right.side)]


def look_up_pair(registration, preprint):
    plan, paper = osf_api.fetch("registration", registration), osf_api.fetch("preprint", preprint)
    return {"reg": plan, "paper": paper, "pair": osf_api.compare_records(plan, paper)}


class Reader:
    """Each public lookup once. After a rate limit, no new one."""

    def __init__(self):
        self.found, self.paused = {}, False

    def __call__(self, function, *args):
        if (function, args) not in self.found:
            if self.paused:
                raise LookupError("paused")
            try:
                self.found[function, args] = function(*args)
            except (osf_api.OSFError, records.RecordError) as error:
                self.found[function, args] = error
                self.paused = getattr(error, "paused", str(error).startswith("OSF rate limit"))
        if isinstance(self.found[function, args], Exception):
            raise LookupError("unavailable")
        return self.found[function, args]


def review_osf(out, row, read):
    """The registration and the preprint, if the preprint links to that registration. Otherwise the case is blocked."""
    pair = (row["registration"], row["preprint"])
    data = read(look_up_pair, *pair)
    if (data["reg"]["id"], data["paper"]["id"]) != pair:
        raise LookupError("unavailable")
    out["pair"] = data["pair"]
    if data["pair"]["link_status"] != "explicit" or data["reg"].get("withdrawn") or data["paper"].get("withdrawn"):
        out.update(status="blocked", note="No usable explicit link between these records. Study comparisons withheld.")
        return None
    return data["reg"], data["paper"]


def review_case(out, row, read):
    registration, preprint = None, None
    if row["registration"]:
        found = review_osf(out, row, read)
        if not found:
            return
        registration, preprint = found
    supplied = any(side[k] for side in (row["plan"], row["report"]) for k in ("text", *FIELDS))
    if registration or supplied:
        out["comparisons"] = compare_sources(row["plan"], row["report"], registration, preprint)
    out.update(status="reviewed", note=(
        "Explicit OSF link. Public excerpts may be incomplete." if registration else
        "Supplied sources only. Study identity has not been independently established." if supplied else
        "Repository metadata only."))
    if registration and supplied:
        out["note"] += " Supplied evidence overrides public excerpts. Confirm its source and version."
    paper = preprint or {}
    expected = row["doi"] or paper.get("preprint_doi") or paper.get("doi") or ""
    for ref in row["finders"]:
        try:
            record = read(records.lookup, ref)
            found = records.assess(record, expected, row["registration"], row["preprint"], paper.get("title"))
            found["note"] += " Reference DOI: " + expected if expected else ""
        except LookupError:
            record, found = None, {"status": "missing", "note": (
                "Lookup paused due to a rate limit." if read.paused else
                "Record or exact version unavailable. Check the ID and provider.")}
        out["finders"].append({"ref": ref, "record": record, **found})
    if any(f["status"] == "missing" for f in out["finders"]):
        out["note"] += " One or more repository checks were incomplete."
        if not out["comparisons"] and not any(f["record"] for f in out["finders"]):
            out["status"] = "error"


def review(rows):
    """One result for each case. A case that fails does not stop the others."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise ValueError("Enter 1 to 50 cases in a JSON array.")
    results, read = [], Reader()
    for number, row in enumerate(rows, 1):
        out = {"label": f"Case {number}", "status": "error", "note": "", "pair": None, "comparisons": [], "finders": []}
        results.append(out)
        try:
            case = normalize(row)
            out["label"] = case["label"] or out["label"]
            review_case(out, case, read)
        except ValueError as error:
            out["note"] = str(error)
        except LookupError:
            out["note"] = ("Public lookup limit reached. Retry outstanding rows later." if read.paused else
                           "Could not verify both public OSF records and versions. Check the IDs or provider.")
    return results


def main(args):
    if not 1 <= len(args) <= 2 or args[0].startswith("--") or args[1:] not in ([], ["--html"], ["--json"]):
        print("Usage: python3 review.py cases.json [--html|--json] > report.html", file=sys.stderr)
        return 2
    try:
        path = Path(args[0])
        if not path.is_file() or path.stat().st_size > 2_000_000:
            raise ValueError
        results = review(json.loads(path.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, RecursionError):
        print("Could not read cases. Use a JSON array of 1–50 cases in a local file up to 2 MB.", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(report.to_json(results) if args[1:] == ["--json"] else report.to_html(results))
    return int(any(r["status"] == "error" or any(not f["record"] for f in r["finders"]) for r in results))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
