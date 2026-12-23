"""Deterministic network substitute for Python Finder smoke/workflow tests. No live traffic.

Usage: python3 -I -B scripts/finder_fixture.py [--offline] PLUGIN/runtime.py
The Python counterpart of finder_fixture.mjs. --offline fails on any request.
"""
import atexit
import importlib.util
import json
import os
import sys
import urllib.parse

TITLE, SECOND, EXCLUDED = "Test citation", "Second fixture citation", "Excluded fixture"
CREATORS = [{"name": "Sample Author"}]


def zenodo(record):
    if record not in (10916799, 8347255):
        raise ValueError("Unknown Zenodo fixture")
    first = record == 10916799
    return {"id": record, "conceptrecid": 4000, "conceptdoi": "10.5281/zenodo.4000",
            "metadata": {"title": TITLE if first else SECOND, "doi": "10.5281/zenodo." + str(record),
                         "publication_date": "2024-04-04", "access_right": "open", "creators": CREATORS,
                         "version": "2" if first else "1", "license": {"id": "cc-by-4.0"} if first else None},
            "files": [{"key": "data.csv", "size": 12 if first else 13, "checksum": "md5:" + ("a" if first else "b") * 32}]}


def main(argv):
    offline = argv[:1] == ["--offline"]
    path = argv[1] if offline else argv[0]
    spec = importlib.util.spec_from_file_location("finder_runtime", path)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    requests, failed = [0], [False]
    if os.environ.get("FINDER_RECEIPT") == "1":
        atexit.register(lambda: print("fixture_requests=" + str(requests[0]), file=sys.stderr))

    def reply(data, status=200, headers=None):
        return runtime.Response(status, headers or {}, [json.dumps(data).encode()])

    def fetch(url, _deadline):
        requests[0] += 1
        if offline:
            failed[0] = True
            raise RuntimeError("Unexpected fetch")
        u = urllib.parse.urlsplit(url)
        params = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
        if u.hostname == "zenodo.org":
            if u.path in ("/api/records", "/api/records/"):
                if "rate limit test" in params.get("q", ""):
                    return runtime.Response(429, {"retry-after": "60"})
                if (not params.get("q") or params.get("page") not in ("1", "2") or params.get("type") != "dataset"
                        or params.get("all_versions") != "true"):
                    raise ValueError("Invalid Zenodo search")
                hits = [zenodo(10916799)] if params["page"] == "1" else [
                    {"id": "invalid", "metadata": {"title": EXCLUDED}}, zenodo(8347255)]
                return reply({"hits": {"hits": hits, "total": {"value": 5, "relation": "eq"}}})
            if u.path in ("/api/records/10916799", "/api/records/8347255"):
                return reply(zenodo(int(u.path.rsplit("/", 1)[1])))
        raise ValueError("Unexpected upstream request")
    runtime.fetch = fetch
    runtime.serve()
    if failed[0]:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
