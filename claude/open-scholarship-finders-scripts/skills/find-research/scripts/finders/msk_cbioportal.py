#!/usr/bin/env python3
"""Finder for Memorial Sloan Kettering cBioPortal: a read-only MCP stdio server using only the Python standard library.

Study descriptions on the public portal that MSK hosts. Many of its studies come from elsewhere.
https://www.cbioportal.org/api/swagger-ui/index.html
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, FinderError, clean, form_encode, get, is_safe_integer, num, text_of, trim)
from lookup import returned_id, serve as serve_lookup  # noqa: E402

ORIGIN = "https://www.cbioportal.org"


def normalize(rid):
    found = re.fullmatch(r"(?:https://www\.cbioportal\.org/study(?:/summary)?\?id=)?([a-z0-9][a-z0-9_.-]{1,119})",
                         trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1)


def study(row, detail=False):
    if get(row, "publicStudy") is False:
        raise FinderError("unavailable")
    rid = returned_id(normalize, get(row, "studyId"))
    title, samples, pmid = clean(get(row, "name"), 400), get(row, "allSampleCount"), clean(get(row, "pmid"), 120)
    if not title:
        raise FinderError("schema")
    record = {"id": rid, "title": title, "url": ORIGIN + "/study?id=" + rid,
              "source": "Public cBioPortal study catalog, hosted by MSK",
              "cancerType": clean(get(row, "cancerTypeId"), 80) or None,
              "samples": num(samples) if is_safe_integer(samples) else None,
              "publication": clean(get(row, "citation"), 300) or None,
              "pmid": pmid if re.fullmatch(r"[0-9]{1,9}(?:, ?[0-9]{1,9})*", pmid) else None}
    if detail:
        record.update(referenceGenome=clean(get(row, "referenceGenome"), 40) or None,
                      imported=clean(get(row, "importDate"), 40) or None,
                      summary=clean(get(row, "description"), 1500) or None)
    return record


async def search(request_json, query, limit, page):
    # The portal matches study names and cancer types. It reports no total here.
    rows = await request_json(ORIGIN + "/api/studies?" + form_encode([
        ("keyword", query), ("projection", "SUMMARY"), ("pageSize", text_of(limit)),
        ("pageNumber", text_of(page - 1))]))
    if not isinstance(rows, list):
        raise FinderError("schema")
    return {"rows": rows, "parse": study}


async def record(request_json, rid):
    found = study(await request_json(ORIGIN + "/api/studies/" + rid), True)
    if found["id"] != rid:
        raise FinderError("schema")
    return found


PROVIDER = {
    "key": "msk_cbioportal", "name": "Memorial Sloan Kettering cBioPortal", "origin": ORIGIN,
    "searchBy": "by a word in the study name or cancer type",
    "idHelp": "Use a study ID such as asclc_msk_2024 or its cBioPortal study link.",
    "normalize": normalize, "search": search, "record": record,
}


def serve():
    serve_lookup(PROVIDER, "0.1.0")


if __name__ == "__main__":
    serve()
