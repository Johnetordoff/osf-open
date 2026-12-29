"""Offline network substitute for the university Finders. Installed only by the offline tests.

Usage: FIXTURE_SOURCE=<source ID> python3 -I -B university/fixture.py PLUGIN/runtime.py
The Python counterpart of the earlier fixture.mjs. There is no network fallback.
Time is simulated: only the runtime's own pauses move the clock, and a request that comes
less than PAUSE_MS after the last one to the same host fails.
"""
import atexit
import importlib.util
import json
import os
import sys
import urllib.parse

PAUSE_MS = 1100


def main(path):
    spec = importlib.util.spec_from_file_location("finder_runtime", path)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    requests = [0]
    clock = [1767225600000]  # 2026-01-01T00:00:00Z
    last_request = {}

    def sleep(ms):
        clock[0] += ms
    runtime.now_ms = lambda: clock[0]
    runtime.sleep = sleep
    atexit.register(lambda: print("fixture_requests=" + str(requests[0]), file=sys.stderr))
    source = os.environ.get("FIXTURE_SOURCE")

    def reply(data):
        return runtime.Response(200, {"content-type": "application/json"}, [json.dumps(data).encode()])

    def fetch(href, _deadline, headers=None):
        requests[0] += 1
        if any(k.lower() in ("authorization", "cookie") for k in headers or {}):
            raise ValueError("unsafe")
        u = urllib.parse.urlsplit(href)
        if clock[0] - last_request.get(u.hostname, -PAUSE_MS) < PAUSE_MS:
            raise ValueError("request without the pause")
        last_request[u.hostname] = clock[0]
        params = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
        if u.hostname == "dataverse.lib.virginia.edu":
            if source != "uva":
                raise ValueError("wrong routing")
            if u.path == "/api/search" and params.get("fq") != "publicationStatus:Published":
                raise ValueError("scope")
            pid = "doi:10.18130/V3/DEMO"
            return reply({"status": "OK", "data": {"items": [{"name": "Demo", "type": "dataset", "published_at": "2026-01-01", "global_id": pid}]}
                          if u.path == "/api/search" else
                          {"versionState": "RELEASED", "datasetPersistentId": pid, "versionNumber": 1, "versionMinorNumber": 0,
                           "metadataBlocks": {"citation": {"fields": [{"typeName": "title", "value": "Demo"}]}}}})
        if u.hostname == "api.datacite.org":
            host = {"gdcc.jhu": "archive.data.jhu.edu", "pu.dataspace": "datacommons.princeton.edu",
                    "uva.libra": "dataverse.lib.virginia.edu", "bl.ucld": "rdr.ucl.ac.uk",
                    "cern.cds": "repository.cern", "monash.repo": "bridges.monash.edu"}.get(source)
            hit = {"id": "10.1234/demo", "relationships": {"client": {"data": {"id": source}}},
                   "attributes": {"state": "findable", "titles": [{"title": "Demo"}], "url": "https://" + str(host) + "/demo"}}
            if u.path == "/dois" and params.get("client-id") == source:
                return reply({"data": [hit]})
            if u.path == "/dois/10.1234%2Fdemo":
                return reply({"data": hit})
            raise ValueError("wrong source")
        if u.hostname != "api.openalex.org":
            raise ValueError("unexpected host")
        hit = {"id": "https://openalex.org/W1234", "display_name": "Demo",
               "locations": [{"source": {"type": "repository", "id": "https://openalex.org/" + str(source)}}]}
        if u.path == "/works" and params.get("filter") == "locations.source.id:" + str(source):
            return reply({"results": [hit]})
        if u.path == "/works/W1234":
            return reply(hit)
        raise ValueError("wrong source")
    runtime.fetch = fetch
    runtime.serve()


if __name__ == "__main__":
    main(sys.argv[1])
