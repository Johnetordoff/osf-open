#!/usr/bin/env python3
"""Finder for Harvard Dataverse: a read-only MCP stdio server using only the Python standard library.

Harvard Dataverse Search and Native APIs. Use published versions exclusively.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, WS, FinderError, clean, either, form_encode, get, is_integer, is_safe_integer, length,
    num, query_words, repository_options, serve as serve_options, text_of, trim, truthy)


def normalize(rid):
    if not isinstance(rid, str) or length(rid) > 320:
        raise FinderError("invalid")
    pid = re.sub(r"^(?:doi:[" + WS + r"]*|https?://(?:dx\.)?doi\.org/|"
                 r"https://dataverse\.harvard\.edu/dataset\.xhtml\?persistentId=doi(?::|%3a))", "", trim(rid),
                 count=1, flags=I)
    pid = re.sub("%2f", "/", pid, flags=I)
    if not re.fullmatch(r"10\.[0-9]{4,9}/[A-Z0-9][A-Z0-9_./-]{1,170}", pid, I) or ".." in pid:
        raise FinderError("invalid")
    return pid


def landing(doi):
    return "https://doi.org/" + doi


def hit(item):
    state = get(item, "versionState")
    if get(item, "type") != "dataset" or (truthy(state) and state != "RELEASED"):
        raise FinderError("schema")
    rid = normalize(get(item, "global_id"))
    authors, count = get(item, "authors"), get(item, "fileCount")
    return {"id": rid, "doi": rid, "url": landing(rid), "title": clean(get(item, "name"), 450),
            "published": clean(get(item, "published_at"), 40) or None,
            "authors": [clean(x, 160) for x in authors[:8]] if isinstance(authors, list) else [],
            "authorCount": len(authors) if isinstance(authors, list) else None,
            "fileCount": num(count) if is_safe_integer(count) else None}


async def search(request_json, query, limit, page):
    params = form_encode([("q", query_words(query, slashes=False)), ("type", "dataset"), ("fq", "publicationStatus:Published"),
                          ("per_page", text_of(limit)), ("start", text_of((page - 1) * limit)),
                          ("show_relevance", "false"), ("show_facets", "false")])
    body = await request_json("https://dataverse.harvard.edu/api/search?" + params)
    data = get(body, "data")
    if get(body, "status") != "OK" or not isinstance(get(data, "items"), list):
        raise FinderError("schema")
    return {"rows": data["items"], "total": get(data, "total_count"), "parse": hit}


async def record(request_json, pid):
    body = await request_json("https://dataverse.harvard.edu/api/datasets/:persistentId/versions/:latest-published?"
                              + form_encode([("persistentId", "doi:" + pid)]))
    d = get(body, "data")
    if (get(body, "status") != "OK" or get(d, "versionState") != "RELEASED"
            or not is_integer(get(d, "versionNumber")) or not is_integer(get(d, "versionMinorNumber"))):
        raise FinderError("unavailable")
    doi = normalize(get(d, "datasetPersistentId"))
    if doi.lower() != pid.lower():
        raise FinderError("schema")
    fields = get(get(get(d, "metadataBlocks"), "citation"), "fields")
    if not isinstance(fields, list):
        raise FinderError("schema")

    def field(k):
        found = next((x for x in fields if get(x, "typeName") == k), None)
        return get(found, "value")
    title = clean(field("title"), 450)
    if not title:
        raise FinderError("schema")
    reported = field("author")
    authors = reported if isinstance(reported, list) else []
    files = d["files"] if isinstance(get(d, "files"), list) else None
    lic = get(d, "license")
    license_text = either(get(lic, "name"), get(lic, "uri"), lic if isinstance(lic, str) else None)

    def size(f):
        n = get(get(f, "dataFile"), "filesize")
        return num(n) if is_safe_integer(n) and float(n) >= 0 else None

    def restricted(f):
        if isinstance(get(f, "restricted"), bool):
            return get(f, "restricted")
        inner = get(get(f, "dataFile"), "restricted")
        return inner if isinstance(inner, bool) else None
    return {"id": doi, "doi": doi, "url": landing(doi), "title": title,
            "authors": [x for x in (clean(get(get(a, "authorName"), "value"), 160) for a in authors[:30]) if x],
            "authorCount": len(authors) if isinstance(reported, list) else None,
            "version": text_of(d["versionNumber"]) + "." + text_of(d["versionMinorNumber"]),
            "published": clean(get(d, "releaseTime"), 40) or None,
            "license": clean(license_text, 200) or None,
            "terms": clean(get(d, "termsOfUse"), 350) or None,
            "summary": clean(get(get(get(field("dsDescription"), 0), "dsDescriptionValue"), "value"), 1400) or None,
            "fileCount": len(files) if files is not None else None,
            "files": [{"name": clean(either(get(f, "label"), get(get(f, "dataFile"), "filename")), 230) or None,
                       "size": size(f), "restricted": restricted(f)} for f in (files or [])[:25]]}


PROVIDER = {
    "key": "harvard_dataverse", "name": "Harvard Dataverse", "version": "1.1.3",
    "idHelp": "A public Harvard Dataverse dataset DOI, with or without a doi: or https://doi.org/ prefix.",
    "origin": "https://dataverse.harvard.edu",
    "normalize": normalize, "search": search, "record": record,
}

def serve():
    serve_options(repository_options(PROVIDER))


if __name__ == "__main__":
    serve()
