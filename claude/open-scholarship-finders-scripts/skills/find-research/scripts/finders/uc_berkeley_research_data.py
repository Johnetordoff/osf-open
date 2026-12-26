#!/usr/bin/env python3
"""Finder for UC Berkeley Research Data: a read-only MCP stdio server using only the Python standard library.

Datasets in Dryad that list an author at UC Berkeley. Dryad holds data from many universities, so every search
asks for Berkeley's ROR ID, and a record without it is never shown as a match.
https://github.com/datadryad/dryad-app/blob/main/public/openapi.yml
"""
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, WS, FinderError, clean, form_encode, get, is_safe_integer, length, num, query_words, string_of, text_of, trim,
    truthy)
from lookup import returned_id, serve as serve_lookup  # noqa: E402

ORIGIN = "https://datadryad.org"
ROR = "https://ror.org/01an7q238"


def normalize(rid):
    if not isinstance(rid, str) or length(rid) > 240:
        raise FinderError("invalid")
    doi = re.sub(r"^(?:doi:[" + WS + r"]*|https?://(?:dx\.)?doi\.org/|"
                 r"https://datadryad\.org/(?:stash/)?dataset/doi(?::|%3a))", "", trim(rid), count=1, flags=I)
    doi = re.sub("%2f", "/", doi, flags=I)
    # Dryad blocks a visitor for a month after an address with one of these words, so refuse them here.
    if (not re.fullmatch(r"10\.[0-9]{4,9}/[a-z0-9][a-z0-9._-]{0,180}", doi, I)
            or re.search(r"\.php|wordpress|wp-(?:admin|json|login)", doi, I)):
        raise FinderError("invalid")
    return doi.lower() if re.fullmatch(r"10\.5061/dryad\..+", doi, I) else doi


def listed(value):
    return value if isinstance(value, list) else []


def name(author):
    return clean(" ".join(p for p in (get(author, "firstName"), get(author, "lastName")) if isinstance(p, str)), 160)


def at_berkeley(author):
    return ROR in (get(author, "affiliationROR"), *(get(a, "identifier") for a in listed(get(author, "affiliations"))))


def dataset(row, detail=False):
    visibility, status = get(row, "visibility"), get(row, "curationStatus")
    if (truthy(get(row, "message")) or (truthy(visibility) and visibility != "public")
            or (truthy(status) and not re.fullmatch("published|embargoed", string_of(status), I))):
        raise FinderError("unavailable")
    authors = listed(get(row, "authors"))
    berkeley = [a for a in authors if at_berkeley(a)]
    if not berkeley:
        raise FinderError("unavailable")
    rid, version = returned_id(normalize, get(row, "identifier")), get(row, "versionNumber")
    # The answer also holds email addresses of authors. They are never copied.
    found = {"id": rid, "doi": rid, "url": "https://doi.org/" + rid, "title": clean(get(row, "title"), 500),
             "source": "Dryad", "authorCount": len(authors),
             "authors": [n for n in map(name, authors[:40 if detail else 8]) if n],
             "berkeleyAuthors": [n for n in map(name, berkeley[:40 if detail else 8]) if n],
             "published": clean(get(row, "publicationDate"), 40) or None,
             "version": num(version) if is_safe_integer(version) else None,
             "status": clean(status, 40) or None, "license": clean(get(row, "license"), 240) or None}
    if detail:
        found.update(keywords=[k for k in (clean(k, 100) for k in listed(get(row, "keywords"))[:20]) if k],
                     summary=clean(get(row, "abstract"), 1400) or None)
    return found


async def search(request_json, query, limit, page):
    data = await request_json(ORIGIN + "/api/v2/search?" + form_encode([
        ("q", query_words(query, slashes=False)), ("affiliation", ROR), ("per_page", text_of(limit)),
        ("page", text_of(page))]))
    rows = get(get(data, "_embedded"), "stash:datasets")
    if not isinstance(rows, list):
        raise FinderError("schema")
    return {"rows": rows, "total": get(data, "total"), "parse": dataset}


async def record(request_json, doi):
    address = ORIGIN + "/api/v2/datasets/" + urllib.parse.quote("doi:" + doi, safe="-_.!~*'()")
    found = dataset(await request_json(address), True)
    if found["id"].lower() != doi.lower() or not found["title"]:
        raise FinderError("schema")
    return found


PROVIDER = {
    "key": "uc_berkeley_research_data", "name": "UC Berkeley Research Data", "origin": ORIGIN,
    "interval": 5000,  # The pause that Dryad's robots.txt asks for.
    "searchBy": "in Dryad with an author at UC Berkeley by public keywords",
    "idHelp": "A DOI or doi.org link for a record that lists {school}'s ROR ID.",
    "idHelpValues": {"school": "UC Berkeley"},
    "normalize": normalize, "search": search, "record": record,
}


def serve():
    serve_lookup(PROVIDER, "0.1.0")


if __name__ == "__main__":
    serve()
