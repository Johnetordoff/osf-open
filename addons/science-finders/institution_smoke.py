#!/usr/bin/env python3
"""One read-only DataCite operation per eligible shared-host window.

Do not run against a cooling-down provider. No automatic retries or fallback.
Usage: python3 institution_smoke.py INSTITUTION exact|search --not-before YYYY-MM-DDTHH:MM:SSZ
"""
import asyncio
import datetime
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finder  # noqa: E402

FIXTURES = {
    "smithsonian": {"id": "10.25573/data.9922148", "query": "herbarium", "titleWords": ["herbarium", "images", "fern"],
                    "source": "Smithsonian Figshare"},
    "crick": {"id": "10.25418/crick.24962133.v1", "query": "CDKL5", "titleWords": ["CDKL5"], "source": "Crick Figshare"},
    "janelia": {"id": "10.25378/janelia.6845348.v4", "query": "visual cortex", "titleWords": ["visual cortex"],
                "source": "Janelia Figshare"},
    "usda": {"id": "10.15482/usda.adc/35043409.v1", "query": "rangeland", "titleWords": ["rangeland"],
             "source": "USDA Ag Data Commons"},
}
_DEADLINE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{3})?Z")


def iso(ms):
    stamp = datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (int(ms) % 1000)


def parse_gate(args, now=None):
    now = finder.now_ms() if now is None else now
    key, phase, flag, deadline, *extra = [*args, None, None, None, None][:max(4, len(args))]
    if (key not in FIXTURES or phase not in ("exact", "search") or flag != "--not-before"
            or not _DEADLINE.fullmatch(deadline or "") or extra):
        raise ValueError("Specify one institution, exact or search, and --not-before verified shared-host UTC deadline.")
    moment = finder.date_parse(deadline)
    if not math.isfinite(moment):
        raise ValueError("Invalid UTC deadline")
    return {"key": key, "phase": phase, "deadline": deadline, "eligible": now >= moment}


async def probe(gate, fetcher=None, now=None, log=print):
    now = now or finder.now_ms
    key, phase, deadline = gate["key"], gate["phase"], gate["deadline"]
    if not gate["eligible"] or now() < finder.date_parse(deadline):
        log({"profile": key, "phase": phase, "status": "SKIPPED_COOLDOWN", "nextEligibleUTC": deadline, "calls": 0})
        return False
    f, calls, throttle = FIXTURES[key], [0], [False]
    upstream = fetcher or finder.fetch

    def counted(url, *rest):
        calls[0] += 1
        if calls[0] != 1:
            raise RuntimeError("probe budget")
        r = upstream(url, *rest)
        log({"profile": key, "phase": phase, "http": r.status})
        if r.status in (429, 503):
            throttle[0] = True
            raw = finder.trim(r.headers.get("retry-after") or "")
            ms = float(raw) * 1000 if re.fullmatch("[0-9]+", raw) else finder.date_parse(raw) - now()
            log({"profile": key, "status": "COOLDOWN",
                 "nextEligibleUTC": iso(now() + max(3_600_000, ms if math.isfinite(ms) else 0))})
        return r
    app = finder.Finder(key, fetcher=counted, now=now)
    try:
        exact = phase == "exact"
        result = await app.call(key + ("_record" if exact else "_search"), {"id": f["id"]} if exact else
                                {"query": f["query"], "limit": 5, "page": 1})
        if result.get("isError"):
            raise RuntimeError(result["content"][0]["text"])
        records = [result["structuredContent"]["record"]] if exact else result["structuredContent"]["records"]
        pattern = finder.PROFILES[key]["pattern"]
        if (not records or len(records) > 5
                or any(not pattern.fullmatch(r["id"]) or r["url"] != "https://doi.org/" + r["id"] or not r["title"] for r in records)):
            raise RuntimeError("Unverified scoped metadata")
        if exact and (records[0]["id"] != f["id"] or not any(w.lower() in records[0]["title"].lower() for w in f["titleWords"])):
            raise RuntimeError("Known public record identity or title did not match")
        log({"profile": key, "phase": phase, "status": "PASS_EXACT_API" if exact else "PASS_SEARCH_API", "calls": calls[0],
             "records": [{k: r[k] for k in ("id", "title", "url", "license", "access")} for r in records],
             "utc": iso(now())})
        return True
    except Exception:
        log({"profile": key, "phase": phase, "status": "THROTTLED" if throttle[0] else "UNVERIFIED", "calls": calls[0],
             "utc": iso(now())})
        return False


def main(argv):
    try:
        gate = parse_gate(argv)
        if not asyncio.run(probe(gate, log=lambda o: print(finder.to_json(o), flush=True))):
            return 1
    except Exception as e:  # noqa: BLE001
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
