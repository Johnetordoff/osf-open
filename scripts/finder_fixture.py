"""Deterministic network substitute for Python Finder smoke/workflow tests. No live traffic.

Usage: python3 -I -B scripts/finder_fixture.py [--offline] PLUGIN/runtime.py [PROFILE]
--offline fails on any request.
Time is simulated in scripts/finder_core.py: only the Finder's own pauses move the clock.
"""
import atexit
import importlib.util
import json
import os
import re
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


def dataverse(pid):
    first = pid == "10.7910/DVN/TJCLKP"
    if not first and pid != "10.7910/DVN/TEST2":
        raise ValueError("Unknown Harvard fixture")
    return {"datasetPersistentId": "doi:" + pid, "versionState": "RELEASED", "versionNumber": 5 if first else 1,
            "versionMinorNumber": 0, "releaseTime": "2024-04-04", "license": {"name": "CC0"} if first else None,
            "termsOfUse": "Verify reuse terms" if first else None,
            "metadataBlocks": {"citation": {"fields": [{"typeName": "title", "value": TITLE if first else SECOND},
                                                       {"typeName": "author", "value": [{"authorName": {"value": "Sample Author"}}]}]}},
            "files": [{"label": "data.csv", "dataFile": {"filesize": 12}, "restricted": not first}]}


def figshare(version):
    if version not in (2, 3):
        raise ValueError("Unknown Figshare fixture")
    return {"id": 7504448, "version": version, "doi": "10.6084/m9.figshare.7504448.v" + str(version),
            "title": TITLE if version == 3 else SECOND, "is_public": True, "published_date": "2024-04-04",
            "authors": [{"full_name": "Sample Author"}], "license": {"name": "CC BY 4.0"} if version == 3 else None,
            "files": [{"name": "data.csv", "size": 13}], "is_embargoed": version == 2}


def dryad(doi):
    first = doi == "10.5061/dryad.j1fd7"
    if not first and doi != "10.5061/dryad.test2":
        raise ValueError("Unknown Dryad fixture")
    return {"identifier": "doi:" + doi, "curationStatus": "Published", "title": TITLE if first else SECOND,
            "publicationDate": "2024-04-04", "authors": [{"firstName": "Sample", "lastName": "Author"}],
            "versionNumber": 2 if first else 1, "license": "CC0" if first else None, "abstract": "Fixture abstract",
            "keywords": ["fixture"]}


def indexed(doi, client):
    polar = client == "pangaea.repository"
    first = doi == ("10.1594/PANGAEA.865017" if polar else "10.17632/by74pydg42.1")
    if not first and doi != ("10.1594/PANGAEA.52349" if polar else "10.17632/scz6zzcwn3.2"):
        raise ValueError("Unknown DataCite fixture")
    return {"id": doi, "type": "dois", "relationships": {"client": {"data": {"type": "clients", "id": client}}},
            "attributes": {"doi": doi, "titles": [{"title": TITLE if first else SECOND}], "state": "findable",
                           "creators": CREATORS, "publicationYear": 2024, "version": "1" if first else "2",
                           "rightsList": [{"rights": "CC BY 4.0"}] if first else [],
                           "descriptions": [{"descriptionType": "Abstract", "description": "Fixture abstract"}],
                           "publisher": "Fixture publisher"}}


def upstream(reply, limited, method, url, body):
    """Answer one request from fixed fixtures, or raise to report a network failure."""
    u = urllib.parse.urlsplit(url)
    params = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
    blocked = "rate limit test" in params.get("q", params.get("query", ""))
    if u.hostname == "dataverse.harvard.edu":
        if u.path == "/api/search":
            if blocked:
                return limited()
            if (not params.get("q") or params.get("type") != "dataset" or params.get("fq") != "publicationStatus:Published"
                    or params.get("start") not in ("0", "3")):
                raise ValueError("Invalid Dataverse query")
            row = {"type": "dataset", "name": TITLE, "global_id": "doi:10.7910/DVN/TJCLKP", "versionState": "RELEASED",
                   "authors": ["Sample Author"], "fileCount": 1}
            items = [row] if params["start"] == "0" else [
                dict(row, versionState="DRAFT", name=EXCLUDED), dict(row, name=SECOND, global_id="doi:10.7910/DVN/TEST2")]
            return reply({"status": "OK", "data": {"items": items, "total_count": 5}})
        if u.path == "/api/datasets/:persistentId/versions/:latest-published":
            pid = params.get("persistentId", "")
            return reply({"status": "OK", "data": dataverse(pid[4:] if pid.startswith("doi:") else pid)})
    if u.hostname == "api.figshare.com":
        if u.path == "/v2/articles/search" and method == "POST":
            search = json.loads(body)
            query, page = search.get("search_for"), search.get("page")
            if "rate limit test" in str(query or ""):
                return limited()
            if not query or page not in (1, 2) or isinstance(page, bool):
                raise ValueError("Invalid Figshare search")
            return reply([figshare(3)] if page == 1 else [
                dict(figshare(3), title=EXCLUDED, is_public=False),
                dict(figshare(2), id=7504449, doi="10.6084/m9.figshare.7504449.v2")])
        m = re.fullmatch(r"/v2/articles/7504448(?:/versions/([23]))?", u.path)
        if m:
            return reply(figshare(int(m.group(1) or 3)))
    if u.hostname == "datadryad.org":
        if u.path == "/api/v2/search":
            if blocked:
                return limited()
            if not params.get("q") or params.get("page") not in ("1", "2"):
                raise ValueError("Invalid Dryad search")
            row = dryad("10.5061/dryad.j1fd7")
            items = [row] if params["page"] == "1" else [
                dict(row, title=EXCLUDED, curationStatus="Withdrawn"), dryad("10.5061/dryad.test2")]
            return reply({"_embedded": {"stash:datasets": items}, "total": 5})
        path = urllib.parse.unquote(u.path)
        if path.startswith("/api/v2/datasets/doi:"):
            return reply(dryad(path[len("/api/v2/datasets/doi:"):]))
    if u.hostname == "api.datacite.org":
        if u.path == "/dois":
            client, query = params.get("client-id"), params.get("query")
            polar = client == "pangaea.repository"
            if not polar and client != "bl.mendeley":
                raise ValueError("Unknown DataCite account")
            if blocked:
                return limited()
            if polar and query != 'titles.title:"sea surface temperature"':
                raise ValueError("Expected title phrase")
            if (not query or params.get("page[number]") not in ("1", "2")
                    or params.get("prefix") != ("10.1594" if polar else "10.17632")):
                raise ValueError("Invalid DataCite search")
            row = indexed("10.1594/PANGAEA.865017" if polar else "10.17632/by74pydg42.1", client)
            items = [row]
            if params["page[number]"] == "2":
                row["attributes"]["titles"] = [{"title": EXCLUDED}]
                row["relationships"]["client"]["data"]["id"] = "other.repository"
                items.append(indexed("10.1594/PANGAEA.52349" if polar else "10.17632/scz6zzcwn3.2", client))
            return reply({"data": items, "meta": {"total": 5}})
        if u.path.startswith("/dois/"):
            doi = u.path[6:]
            return reply({"data": indexed(doi, "pangaea.repository" if doi.startswith("10.1594/") else "bl.mendeley")})
    if u.hostname == "zenodo.org":
        if u.path in ("/api/records", "/api/records/"):
            if blocked:
                return limited()
            if (not params.get("q") or params.get("page") not in ("1", "2") or params.get("type") != "dataset"
                    or params.get("all_versions") != "true"):
                raise ValueError("Invalid Zenodo search")
            hits = [zenodo(10916799)] if params["page"] == "1" else [
                {"id": "invalid", "metadata": {"title": EXCLUDED}}, zenodo(8347255)]
            return reply({"hits": {"hits": hits, "total": {"value": 5, "relation": "eq"}}})
        if u.path in ("/api/records/10916799", "/api/records/8347255"):
            return reply(zenodo(int(u.path.rsplit("/", 1)[1])))
    raise ValueError("Unexpected upstream request")


def main(argv):
    offline = argv[:1] == ["--offline"]
    path, *rest = argv[1:] if offline else argv
    sys.argv = [path, *rest]  # A science Finder takes its profile key as an argument.
    spec = importlib.util.spec_from_file_location("finder_runtime", path)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    # Repository Finders share scripts/finder_core.py, which owns the transport.
    transport = sys.modules.get("finder_core", runtime)
    requests, failed, paused = [0], [False], [0]
    if os.environ.get("FINDER_RECEIPT") == "1":
        atexit.register(lambda: print("fixture_requests=%d\nfixture_pause_ms=%d" % (requests[0], paused[0]), file=sys.stderr))
    if transport is not runtime:
        async def sleep(seconds):
            paused[0] += round(seconds * 1000)
        transport.now_ms = lambda: 1767225600000 + paused[0]  # 2026-01-01T00:00:00Z
        transport.sleep = sleep

    def reply(data, status=200, headers=None):
        return transport.Response(status, headers or {}, [json.dumps(data).encode()])

    def limited():
        return transport.Response(429, {"retry-after": "60"})

    def fetch(url, _deadline, method="GET", body=None, headers=None):
        requests[0] += 1
        if offline:
            failed[0] = True
            raise RuntimeError("Unexpected fetch")
        if any(k.lower() in ("authorization", "cookie") for k in (headers or {})):
            raise ValueError("Unexpected transport options")
        return upstream(reply, limited, method, url, body)
    transport.fetch = fetch
    runtime.serve()
    if failed[0]:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
