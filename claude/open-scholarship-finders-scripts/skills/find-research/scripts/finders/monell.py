#!/usr/bin/env python3
"""Finder for Monell Chemical Senses Center: a read-only MCP stdio server using only the Python standard library.

PubMed records in Europe PMC whose author affiliation names the center.
https://europepmc.org/RestfulWebService
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import I, FinderError, clean, form_encode, get, text_of, trim  # noqa: E402
from lookup import returned_id, serve as serve_lookup  # noqa: E402

ORIGIN = "https://www.ebi.ac.uk"
AFFILIATION = "Monell Chemical Senses"
SCOPE = ' AND AFF:"' + AFFILIATION + '" AND SRC:MED'


def normalize(rid):
    found = re.fullmatch(r"(?:pmid:[ ]*|https://pubmed\.ncbi\.nlm\.nih\.gov/)?([1-9][0-9]{0,8})/?",
                         trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1)


def words(query):
    """Plain words that must all match. Search operators could widen the affiliation limit."""
    kept = [w for w in re.sub(r'["()\[\]{}:\\^~*?]', " ", query).split() if not re.fullmatch("and|or|not", w, I)]
    if not kept:
        raise FinderError("invalid")
    return "(" + " AND ".join('"' + w + '"' for w in kept) + ")"


def article(row, detail=False):
    if get(row, "source") != "MED":
        raise FinderError("unavailable")
    rid, title = returned_id(normalize, clean(get(row, "pmid"), 12)), clean(get(row, "title"), 600)
    if not title:
        raise FinderError("schema")
    names = [n for n in (trim(n) for n in clean(get(row, "authorString"), 4000).rstrip(".").split(",")) if n]
    doi = clean(get(row, "doi"), 200)
    record = {"id": rid, "title": title, "url": "https://pubmed.ncbi.nlm.nih.gov/" + rid + "/",
              "source": "PubMed record in Europe PMC",
              "authors": names[:40 if detail else 8], "authorCount": len(names) or None,
              "journal": clean(get(row, "journalTitle"), 200) or clean(
                  get(get(get(row, "journalInfo"), "journal"), "title"), 200) or None,
              "published": clean(get(row, "firstPublicationDate"), 20) or clean(get(row, "pubYear"), 8) or None,
              "doi": doi if re.fullmatch(r"10\.[0-9]{4,9}/[^ ]+", doi) else None}
    if detail:
        record["summary"] = clean(get(row, "abstractText"), 1500) or None
    return record


async def find(request_json, query, size, result_type):
    data = await request_json(ORIGIN + "/europepmc/webservices/rest/search?" + form_encode([
        ("query", query + SCOPE), ("format", "json"), ("resultType", result_type), ("pageSize", text_of(size))]))
    rows = get(get(data, "resultList"), "result")
    if not isinstance(rows, list):
        raise FinderError("schema")
    return rows, get(data, "hitCount")


async def search(request_json, query, limit, page):
    # Results page with cursors, not numbers. One request covers every row up to the wanted page.
    rows, total = await find(request_json, words(query), limit * page, "lite")
    return {"rows": rows[limit * (page - 1):], "parse": article, "total": total}


async def record(request_json, rid):
    for row in (await find(request_json, "EXT_ID:" + rid, 5, "core"))[0]:
        found = article(row, True)
        if found["id"] == rid:
            return found
    raise FinderError("unavailable")


PROVIDER = {
    "key": "monell", "name": "Monell Chemical Senses Center", "origin": ORIGIN,
    "searchBy": "in PubMed with a Monell author affiliation. Every keyword must match",
    "idHelp": "Use the PubMed ID or PubMed link of an article with a Monell author affiliation.",
    "normalize": normalize, "search": search, "record": record,
}


def serve():
    serve_lookup(PROVIDER, "0.1.1")


if __name__ == "__main__":
    serve()
