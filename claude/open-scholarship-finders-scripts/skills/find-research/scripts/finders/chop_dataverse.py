#!/usr/bin/env python3
"""Finder for CHOP Dataverse: a read-only MCP stdio server using only the Python standard library.

The Children's Hospital of Philadelphia collection in Harvard Dataverse. The host also serves other
institutions, so every request, lookups included, is limited to that collection.
https://guides.dataverse.org/en/latest/api/search.html
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, WS, FinderError, clean, form_encode, get, is_safe_integer, length, num, query_words, text_of, trim, truthy)
from lookup import returned_id, serve as serve_lookup  # noqa: E402

ORIGIN = "https://dataverse.harvard.edu"
COLLECTION = "chop"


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


def dataset(item, detail=False):
    state = get(item, "versionState")
    if get(item, "type") != "dataset" or (truthy(state) and state != "RELEASED"):
        raise FinderError("schema")
    rid = returned_id(normalize, get(item, "global_id"))
    authors, count = get(item, "authors"), get(item, "fileCount")
    major, minor = get(item, "majorVersion"), get(item, "minorVersion")
    record = {"id": rid, "doi": rid, "url": "https://doi.org/" + rid, "title": clean(get(item, "name"), 450),
              "source": "CHOP collection in Harvard Dataverse",
              "authors": [clean(x, 160) for x in authors[:40 if detail else 8]] if isinstance(authors, list) else [],
              "authorCount": len(authors) if isinstance(authors, list) else None,
              "published": clean(get(item, "published_at"), 40) or None,
              "version": (text_of(major) + "." + text_of(minor)
                          if is_safe_integer(major) and is_safe_integer(minor) else None),
              "fileCount": num(count) if is_safe_integer(count) else None}
    if detail:
        subjects = get(item, "subjects")
        record.update(collection=clean(get(item, "name_of_dataverse"), 200) or None,
                      subjects=[clean(s, 120) for s in subjects[:20]] if isinstance(subjects, list) else [],
                      summary=clean(get(item, "description"), 1400) or None)
    return record


async def find(request_json, query, limit, start):
    body = await request_json(ORIGIN + "/api/search?" + form_encode([
        ("q", query), ("type", "dataset"), ("subtree", COLLECTION), ("fq", "publicationStatus:Published"),
        ("per_page", text_of(limit)), ("start", text_of(start))]))
    data = get(body, "data")
    if get(body, "status") != "OK" or not isinstance(get(data, "items"), list):
        raise FinderError("schema")
    return data


async def search(request_json, query, limit, page):
    data = await find(request_json, query_words(query, slashes=False), limit, (page - 1) * limit)
    return {"rows": data["items"], "total": get(data, "total_count"), "parse": dataset}


async def record(request_json, pid):
    # A dataset record does not name its collection tree, so look the DOI up inside the collection.
    for item in (await find(request_json, 'dsPersistentId:"doi:' + pid + '"', 5, 0))["items"]:
        found = dataset(item, True)
        if found["id"].lower() == pid.lower() and found["title"]:
            return found
    raise FinderError("unavailable")


PROVIDER = {
    "key": "chop_dataverse", "name": "CHOP Dataverse", "origin": ORIGIN,
    "searchBy": "from the Children's Hospital of Philadelphia collection by public keywords",
    "idHelp": "Use the DOI of a dataset in the CHOP collection, with or without a doi: or https://doi.org/ prefix.",
    "normalize": normalize, "search": search, "record": record,
}


def serve():
    serve_lookup(PROVIDER, "0.1.1")


if __name__ == "__main__":
    serve()
