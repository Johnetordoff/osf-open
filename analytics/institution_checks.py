"""Reviewer check for the one-hit UVA prototype. No network or record storage.

Pass the result of one approved uva_search(doi, size=1) and the intended DOI.
False leaves citation identity unverified. Do not automatically repeat a search
or treat the ordering of keyword search as a guarantee of an exact match.
"""
import re


def exact_libradata(rows, doi):
    if not isinstance(doi, str) or not re.fullmatch(r"10\.18130/[A-Za-z0-9._/-]+", doi):
        return False
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return False
    row = rows[0]
    title, identifier, source = (row.get(key) for key in ("title", "id", "source"))
    return (row.get("provider") == "uva-libradata"
            and isinstance(title, str) and bool(title.strip())
            and isinstance(identifier, str) and identifier.lower() == "doi:" + doi.lower()
            and isinstance(source, str) and source.lower() == "https://doi.org/" + doi.lower())
