"""Reviewer check for a published UVA citation. No network or record storage.

Pass the result of one approved uva_search(doi, size=1), the intended DOI
and expected_version="1.0" for the pinned hourly fixture. Other releases
require separate review when the expected version changes.
False leaves citation identity unverified. Do not automatically repeat a search
or treat the ordering of keyword search as a guarantee of an exact match.
"""
import re


def exact_libradata(rows, doi, *, expected_version=None):
    if not isinstance(doi, str) or not re.fullmatch(r"10\.18130/[A-Za-z0-9._/-]+", doi):
        return False
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return False
    row = rows[0]
    version = row.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[1-9][0-9]*\.(0|[1-9][0-9]*)", version):
        return False
    if expected_version is not None and version != expected_version:
        return False
    title, identifier, source = (row.get(key) for key in ("title", "id", "source"))
    return (row.get("provider") == "uva-libradata"
            and isinstance(title, str) and bool(title.strip())
            and isinstance(identifier, str) and identifier.lower() == "doi:" + doi.lower()
            and isinstance(source, str) and source.lower() == "https://doi.org/" + doi.lower())
