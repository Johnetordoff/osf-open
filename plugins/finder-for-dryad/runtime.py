#!/usr/bin/env python3
"""Finder for Dryad: a read-only MCP stdio server using only the Python standard library.

https://github.com/datadryad/dryad-app/blob/main/public/openapi.yml
Direct public metadata requests only. Dryad hosts other DOI prefixes too,
e.g. 10.6078/D18H32, so verify membership against Dryad's own response.
"""
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, WS, FinderError, clean, either, form_encode, get, is_safe_integer, join, length, num,
    repository_options, serve as serve_options, string_of, text_of, trim, truthy)


def normalize(rid):
    if not isinstance(rid, str) or length(rid) > 240:
        raise FinderError("invalid")
    doi = re.sub(r"^(?:doi:[" + WS + r"]*|https?://(?:dx\.)?doi\.org/|https?://(?:www\.)?datadryad\.org/(?:stash/)?dataset/doi(?::|%3a))",
                 "", trim(rid), count=1, flags=I)
    doi = re.sub("%2f", "/", doi, count=1, flags=I)
    if not re.fullmatch(r"10\.[0-9]{4,9}/[a-z0-9][a-z0-9._-]{0,180}", doi, I):
        raise FinderError("invalid")
    return doi.lower() if re.fullmatch(r"10\.5061/dryad\..+", doi, I) else doi


def metadata(row, detail):
    status = get(row, "curationStatus")
    visibility = get(row, "visibility")
    if (not truthy(row) or truthy(get(row, "message")) or (truthy(visibility) and visibility != "public")
            or (truthy(status) and not re.fullmatch("published|embargoed", string_of(status), I))):
        raise FinderError("unavailable")
    try:
        rid = normalize(get(row, "identifier"))
    except Exception:
        raise FinderError("schema") from None
    title = clean(row["title"], 500) if isinstance(get(row, "title"), str) else ""
    if not title:
        raise FinderError("schema")
    reported = get(row, "authors")
    names = reported if isinstance(reported, list) else []

    def author(a):
        name = trim(join([v for v in (get(a, "firstName"), get(a, "lastName")) if isinstance(v, str)], " "))
        return clean(either(name, get(a, "name"), get(a, "organization")), 160)
    version = get(row, "versionNumber")
    result = {
        "id": rid, "title": title, "doi": rid, "url": "https://doi.org/" + rid,
        "authors": [x for x in (author(a) for a in names[:40 if detail else 5]) if x],
        "authorCount": len(names) if isinstance(reported, list) else None,
        "date": clean(either(get(row, "publicationDate"), ""), 32) or None,
        "version": num(version) if is_safe_integer(version) and float(version) > 0 else None,
        "status": clean(either(status, ""), 40) or None,
        "license": clean(row["license"], 240) if isinstance(get(row, "license"), str) else None,
    }
    if detail:
        result["summary"] = clean(either(get(row, "abstract"), ""), 1600) or None
        words = get(row, "keywords")
        result["keywords"] = [clean(k, 100) for k in words[:18] if isinstance(k, str)] if isinstance(words, list) else []
    return result


async def search(request_json, query, limit, page):
    params = form_encode([("q", query), ("per_page", text_of(limit)), ("page", text_of(page))])
    data = await request_json("https://datadryad.org/api/v2/search?" + params)
    rows = get(get(data, "_embedded"), "stash:datasets")
    if not isinstance(rows, list):
        raise FinderError("schema")
    return {"rows": rows, "parse": lambda row: metadata(row, False), "total": get(data, "total")}


async def record(request_json, doi):
    data = await request_json("https://datadryad.org/api/v2/datasets/"
                              + urllib.parse.quote("doi:" + doi, safe="-_.!~*'()"))
    result = metadata(data, True)
    if result["id"].lower() != doi.lower():
        raise FinderError("schema")
    return result


PROVIDER = {
    "key": "dryad", "name": "Dryad", "version": "1.1.3",
    "idHelp": "A Dryad dataset DOI, with or without a doi: or https://doi.org/ prefix.",
    "origin": "https://datadryad.org",
    "interval": 2200,  # Dryad allows 30 anonymous requests a minute, including the initial pair.
    "normalize": normalize, "search": search, "record": record,
}

def serve():
    serve_options(repository_options(PROVIDER))


if __name__ == "__main__":
    serve()
