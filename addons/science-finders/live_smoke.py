#!/usr/bin/env python3
"""One bounded public smoke run. No retries; stop the affected profile on any error.

Operator must coordinate provider quotas BEFORE launching. No credentials,
downloaded files, external account access, or research writes.
Usage: python3 live_smoke.py earthdata|sciencebase|osti
"""
import asyncio
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finder  # noqa: E402
from institution_smoke import iso  # noqa: E402

FIXTURES = {
    "earthdata": {"id": "C1214470488-ASF", "query": "SENTINEL-1A_SLC", "expected": lambda r: r["shortName"] == "SENTINEL-1A_SLC"},
    "sciencebase": {"id": "58f7fadae4b0b7ea5451fc5c", "query": "coastal", "expected": lambda r: bool(r["title"])},
    "osti": {"id": "1846021", "query": "photovoltaic", "expected": lambda r: r["doi"] == "10.25984/1846021"
             and re.search("Photovoltaic Data Acquisition", r["title"], re.I) is not None},
}


def emit(value):
    print(finder.to_json(value), flush=True)


def brief(r):
    return {"id": r["id"], "title": r["title"], "url": r["url"], "doi": r.get("doi"), "datasetVersion": r.get("datasetVersion"),
            "license": r.get("license"), "access": r["access"]}


async def smoke(key):
    f, calls = FIXTURES[key], [0]

    def fetcher(url, *rest):
        calls[0] += 1
        res = finder.fetch(url, *rest)
        # HTTP codes only; no raw request, headers, or payload.
        emit({"profile": key, "call": calls[0], "http": res.status})
        if res.status in (429, 503):
            raw = res.headers.get("retry-after") or ""
            ms = float(raw) * 1000 if re.fullmatch("[0-9]+", raw) else finder.date_parse(raw) - finder.now_ms()
            emit({"profile": key, "status": "cooldown",
                  "nextEligibleUTC": iso(finder.now_ms() + max(3600000, ms if math.isfinite(ms) else 0))})
        return res
    app = finder.Finder(key, fetcher=fetcher)

    async def invoke(name, args):
        r = await app.call(key + "_" + name, args)
        if r.get("isError"):
            raise RuntimeError(r["content"][0]["text"])
        return r["structuredContent"]
    try:
        record = (await invoke("record", {"id": f["id"]}))["record"]
        assert record["id"] == f["id"] and f["expected"](record), "Known public record did not match expected metadata"
        assert record["title"] and record["url"].startswith("https://")
        emit({"profile": key, "check": "exact", "result": "pass", "record": brief(record)})
        await asyncio.sleep(1.3)
        got = await invoke("search", {"query": f["query"], "limit": 5, "page": 1})
        assert 0 < len(got["records"]) <= 5, "Search returned no bounded results"
        first = got["records"][0]
        emit({"profile": key, "check": "search", "result": "pass", "count": len(got["records"]), "record": brief(first)})
        if first["id"] == record["id"]:
            assert first["title"] == record["title"]
            emit({"profile": key, "check": "search exact identity", "result": "pass", "recordReused": True})
        else:
            await asyncio.sleep(1.3)
            x = (await invoke("record", {"id": first["id"]}))["record"]
            assert (x["id"], x["title"], x["url"]) == (first["id"], first["title"], first["url"])
            emit({"profile": key, "check": "search exact identity", "result": "pass", "record": brief(x)})
        emit({"profile": key, "status": "PASS_LIVE_API", "calls": calls[0], "utc": iso(finder.now_ms())})
        return 0
    except Exception as e:  # noqa: BLE001
        emit({"profile": key, "status": "UNVERIFIED", "calls": calls[0], "reason": str(e), "utc": iso(finder.now_ms())})
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in FIXTURES:
        sys.exit("Specify exactly one provider key")
    sys.exit(asyncio.run(smoke(sys.argv[1])))
