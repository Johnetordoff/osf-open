#!/usr/bin/env python3
"""Finder for The Wistar Institute: a read-only MCP stdio server using only the Python standard library.

Series in NCBI GEO whose submitter account names the institute.
https://www.ncbi.nlm.nih.gov/geo/info/geo_paccess.html
https://www.ncbi.nlm.nih.gov/geo/info/qqtutorial.html
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, FinderError, clean, form_encode, get, is_safe_integer, num, text_of, trim)
from lookup import returned_id, serve as serve_lookup  # noqa: E402

ORIGIN = "https://eutils.ncbi.nlm.nih.gov"
API = ORIGIN + "/entrez/eutils/"
# The institute field matches a whole name as the submitter typed it, not single words.
SCOPE = ' AND ("The Wistar Institute"[INST] OR "Wistar Institute"[INST] OR Wistar*[INST]) AND gse[ETYP]'
INSTITUTE = re.compile(r"\[[^\[\]]*inst[^\[\]]*\]", I)


def normalize(rid):
    found = re.fullmatch(r"(?:https://www\.ncbi\.nlm\.nih\.gov/geo/query/acc\.cgi\?acc=)?(GSE[1-9][0-9]{0,8})",
                         trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1).upper()


def words(query):
    """Plain words that must all match. Field tags and operators could widen the institute limit."""
    kept = [w for w in re.sub(r'["()\[\]{}:*]', " ", query).split() if not re.fullmatch("and|or|not", w, I)]
    if not kept:
        raise FinderError("invalid")
    return "(" + " AND ".join(kept) + ")"


def series(row, detail=False):
    rid = returned_id(normalize, get(row, "accession"))
    title, samples = clean(get(row, "title"), 500), get(row, "n_samples")
    if not title:
        raise FinderError("schema")
    record = {"id": rid, "title": title, "url": "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=" + rid,
              "source": "NCBI GEO series, submitter institute Wistar", "type": clean(get(row, "gdstype"), 200) or None,
              "organism": clean(get(row, "taxon"), 200) or None,
              "samples": num(samples) if is_safe_integer(samples) else None,
              "published": clean(get(row, "pdat"), 20).replace("/", "-") or None}
    if detail:
        pmids = get(row, "pubmedids")
        record.update(pmids=[clean(text_of(p), 12) for p in pmids[:10]] if isinstance(pmids, list) else [],
                      summary=clean(get(row, "summary"), 1500) or None)
    return record


async def find(request_json, term, size, start):
    params = [("db", "gds"), ("retmode", "json"), ("tool", "finder-for-wistar")]
    found = get(await request_json(API + "esearch.fcgi?" + form_encode(
        params + [("term", term + SCOPE), ("retmax", text_of(size)), ("retstart", text_of(start))])), "esearchresult")
    ids, missed = get(found, "idlist"), get(found, "errorlist")
    if not isinstance(ids, list) or get(missed, "fieldsnotfound"):
        raise FinderError("schema")
    # NCBI drops a word it does not know and searches for the rest. That is no match here.
    if not ids or any(not INSTITUTE.search(text_of(p)) for p in get(missed, "phrasesnotfound") or []):
        return [], 0
    # Rows mean nothing unless the search that NCBI ran kept the institute limit.
    if (not INSTITUTE.search(text_of(get(found, "querytranslation")))
            or not all(isinstance(i, str) and re.fullmatch("[0-9]{1,12}", i) for i in ids)):
        raise FinderError("schema")
    result = get(await request_json(API + "esummary.fcgi?" + form_encode(
        params + [("id", ",".join(ids[:size]))])), "result")
    if not isinstance(result, dict):
        raise FinderError("schema")
    count = clean(get(found, "count"), 12)
    return [result.get(i) for i in ids[:size]], int(count) if re.fullmatch("[0-9]+", count) else None


async def search(request_json, query, limit, page):
    rows, total = await find(request_json, words(query), limit, (page - 1) * limit)
    return {"rows": rows, "parse": series, "total": total}


async def record(request_json, rid):
    for row in (await find(request_json, rid + "[ACCN]", 5, 0))[0]:
        found = series(row, True)
        if found["id"] == rid:
            return found
    raise FinderError("unavailable")


PROVIDER = {
    "key": "wistar", "name": "The Wistar Institute", "origin": ORIGIN,
    "searchBy": "from NCBI GEO series submitted by the institute. Every keyword must match",
    "idHelp": "Use a GEO series accession such as GSE327032, or its GEO link.",
    "normalize": normalize, "search": search, "record": record,
}


def serve():
    serve_lookup(PROVIDER, "0.1.1")


if __name__ == "__main__":
    serve()
