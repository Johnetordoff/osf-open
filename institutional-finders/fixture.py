"""Offline provider stub for the generated institutional Finders. No live traffic.

Usage: python3 -I -B fixture.py FINDER/runtime.py
Simulates a provider clock to exercise pacing and cooldown without sleeping for every request.
"""
import atexit
import importlib.util
import json
import sys
import urllib.parse

TITLE = "Synthetic institutional citation"


def main(path):
    spec = importlib.util.spec_from_file_location("finder_runtime", path)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    state = {"calls": 0, "tick": 1767225600000}  # 2026-01-01T00:00:00Z
    runtime.now_ms = lambda: state["tick"]
    atexit.register(lambda: print("fixture_requests=" + str(state["calls"]), file=sys.stderr))

    def reply(data, status=200, headers=None):
        return runtime.Response(status, headers or {}, [json.dumps(data).encode()])

    def fetch(url, _deadline, headers):
        state["calls"] += 1
        state["tick"] += 1250
        if any(k.lower() in ("authorization", "cookie") for k in headers):
            raise ValueError("unsafe transport")
        u = urllib.parse.urlsplit(url)
        params = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
        origin = u.scheme + "://" + u.netloc
        yale, ucla = origin == "https://dataverse.yale.edu", origin == "https://dataverse.ucla.edu"
        rid = "10.60600/YU/TEST01" if yale else "10.25346/S6/TEST01"
        query = params.get("q")
        if query == "limit fixture":
            return runtime.Response(429, {"retry-after": "90"})
        if query == "offline fixture":
            return runtime.Response(404, {})
        if query == "redirect fixture":
            return runtime.Response(302, {"location": "https://example.invalid/"})
        if query == "huge fixture":
            return runtime.Response(200, {"content-length": "8000001"}, [b"{}"])
        if query == "unreadable fixture":
            return runtime.Response(200, {}, [b"invalid"])

        def rows(row, following, hidden, second_page):
            if query == "empty fixture":
                return []
            if query == "invalid fixture":
                return [None, hidden]
            if second_page:
                return [None, hidden, following, following]
            return [row]
        if yale or ucla:
            if u.path == "/api/search":
                if params.get("fq") != "publicationStatus:Published" or params.get("type") != "dataset":
                    raise ValueError("unsafe scope")
                row = {"global_id": "doi:" + rid, "type": "dataset", "name": TITLE, "published_at": "2026-01-01"}
                following = dict(row, global_id="doi:" + rid.replace("01", "02", 1), name="Second citation")
                hidden = dict(row, versionState="DRAFT", name="never-return")
                items = rows(row, following, hidden, params.get("start") == "4")
                return reply({"status": "OK", "data": {"items": items, "total_count": 8 if items else 0}})
            if u.path == "/api/datasets/:persistentId/versions/:latest-published":
                pid = params.get("persistentId", "")
                draft = pid.endswith("DRAFT1")
                return reply({"status": "OK", "data": {
                    "datasetPersistentId": pid if draft else "doi:" + rid, "versionState": "DRAFT" if draft else "RELEASED",
                    "versionNumber": 1, "versionMinorNumber": 0,
                    "metadataBlocks": {"citation": {"fields": [None, {"typeName": "title", "value": TITLE}]}},
                    "termsOfUse": "https://example.invalid/?signature=never-return",
                    "files": [{"restricted": True, "label": "do-not-return-filename"}]}})
        elif origin in ("https://data.caltech.edu", "https://prism.northwestern.edu"):
            prism = origin == "https://prism.northwestern.edu"
            prefix = "10.18131" if prism else "10.22002"
            row = {"id": "abcde-fghij", "is_published": True, "access": {"record": "public", "files": "restricted"},
                   "metadata": {"title": TITLE, "publication_date": "2026-01-01"}, "pids": {"doi": {"identifier": prefix + "/fixture"}},
                   "files": {"entries": {"private": "never-return"}}}
            if u.path == "/api/records":
                following = dict(row, id="abcde-fghik", pids={"doi": {"identifier": prefix + "/fixture2"}},
                                 metadata={"title": "Second citation", "creators": [{"person_or_org": {"given_name": "A", "family_name": "Researcher"}}]},
                                 access={"record": "public", "files": "public", "embargo": {"active": True}})
                hidden = dict(row, id="draft-test1", is_published=False, metadata={"title": "never-return"})
                hits = rows(row, following, hidden, params.get("page") == "2")
                return reply({"hits": {"hits": hits, "total": {"value": 8 if hits else 0, "relation": "gte" if hits else "eq"}}})
            if u.path in ("/api/records/abcde-fghij", "/api/records/aaaaa-bbbbb"):
                return reply(row)
            if u.path == "/api/records/wrong-scope":
                other = "10.22002" if prism else "10.18131"
                return reply(dict(row, id="wrong-scope", pids={"doi": {"identifier": other + "/fixture"}}))
            if u.path == "/api/records/draft-test1":
                return reply(dict(row, id="draft-test1", is_published=False))
        raise ValueError("unexpected provider request")
    runtime.fetch = fetch
    runtime.serve()


if __name__ == "__main__":
    main(sys.argv[1])
