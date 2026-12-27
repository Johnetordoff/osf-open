#!/usr/bin/env python3
"""Finder for Figshare: a read-only MCP stdio server using only the Python standard library.

Public Article endpoints only. Never follow a supplied URL or fetch linked files.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, WS, FinderError, clean, either, get, is_safe_integer, length, num, repository_options,
    serve as serve_options, string_of, text_of, to_json, trim, truthy)

FIGSHARE_API = "https://api.figshare.com/v2/articles"
TYPES = ("dataset|figure|media|fileset|poster|paper|presentation|thesis|code|metadata|preprint|"
         "journal_contribution|software|book|report|online_resource|other")


def _digits(s):
    return re.fullmatch("[0-9]+", s) is not None


def normalize(rid):
    if not isinstance(rid, str) or length(rid) > 1024:
        raise FinderError("invalid")
    raw = trim(rid)
    token = re.sub(r"^(?:(?:https://(?:dx\.)?doi\.org/|doi:[" + WS + r"]*)?10\.6084/m9\.figshare\.)", "", raw,
                   count=1, flags=I)
    if re.fullmatch(r"[1-9][0-9]{0,14}(?:\.v[1-9][0-9]{0,5})?", token, I):
        return token.lower()
    api = re.fullmatch(r"https://api\.figshare\.com/v2/articles/([1-9][0-9]{0,14})(?:/versions/([1-9][0-9]{0,5}))?/?",
                       raw, I)
    if api:
        return api.group(1) + (".v" + api.group(2) if api.group(2) else "")
    article = re.fullmatch(r"https://(?:[a-z0-9-]+\.)*figshare\.com/articles/([^?#\\" + WS + r"]+)/?", raw, I)
    if not article:
        raise FinderError("invalid")
    path = article.group(1)
    parts = (path[:-1] if path.endswith("/") else path).split("/")
    if any(not s or s in (".", "..") or re.search("%(?:2f|5c|2e)", s, I) for s in parts):
        raise FinderError("invalid")
    # Current links end in /type/slug/id[/version]. Older links omit type and/or slug.
    if len(parts) > 2 and _digits(parts[0]):
        raise FinderError("invalid")
    numeric_tail = len(parts) == 3 and _digits(parts[1])
    old_version = numeric_tail and not re.fullmatch("(?:" + TYPES + ")", parts[0], I)
    # A type followed by two numbers can be a numeric slug or an omitted slug.
    if numeric_tail and not old_version:
        raise FinderError("invalid")
    pinned = old_version or len(parts) == 4 or (len(parts) == 2 and _digits(parts[0]))
    v = parts.pop() if pinned else None
    key = parts.pop()
    if (len(parts) > 2 or not re.fullmatch("[1-9][0-9]{0,14}", key)
            or (v and not re.fullmatch("[1-9][0-9]{0,5}", v)) or "versions" in parts):
        raise FinderError("invalid")
    return key + (".v" + v if v else "")


def _split(s):
    parts = s.split(".v")
    return parts[0], (parts[1] if len(parts) > 1 else None)


def article(item, requested=None):
    rid = get(item, "id")
    if not isinstance(rid, str) and not is_safe_integer(rid):
        raise FinderError("schema")
    key = text_of(rid)
    title = clean(item["title"], 400) if isinstance(get(item, "title"), str) else ""
    if (not re.fullmatch("[1-9][0-9]{0,14}", key) or not title or get(item, "is_public") is False
            or re.fullmatch("(?:draft|private|withdrawn)", string_of(get(item, "status")), I)
            or get(item, "is_active") is False):
        raise FinderError("unavailable")
    expected, pin = _split(requested or key)
    if key != expected or (pin and string_of(get(item, "version")) != pin):
        raise FinderError("unavailable")
    ident = requested or key
    url = FIGSHARE_API + "/" + key + ("/versions/" + pin if pin else "")
    for link in (get(item, "url_public_html"), get(item, "figshare_url")):
        if not isinstance(link, str) or not link.startswith("https://"):
            continue
        try:
            if normalize(link) == ident:
                url = link
                break
        except Exception:
            pass  # Keep the verified API link if the publisher uses a custom domain.
    doi = get(item, "doi")
    doi = doi if isinstance(doi, str) and re.fullmatch(r"10\.[0-9]{4,9}/[-A-Za-z0-9._;()/:+]{1,200}", doi, I) else None
    if doi and re.fullmatch(r"10\.6084/m9\.figshare\.[0-9]+(?:\.v[0-9]+)?", doi, I):
        doi_key, doi_version = _split(normalize(doi))
        if doi_key != key or (doi_version and truthy(get(item, "version"))
                              and doi_version != string_of(get(item, "version"))):
            raise FinderError("unavailable")
        if pin and doi_version == pin:
            url = "https://doi.org/" + doi
    return {"id": ident, "title": title, "url": url, "doi": doi,
            "type": clean(either(get(item, "defined_type_name"), ""), 80) or None,
            "published": clean(either(get(item, "published_date"), ""), 40) or None}


async def search(request_json, query, limit, page):
    rows = await request_json(FIGSHARE_API + "/search", "POST",
                              to_json({"search_for": query, "page_size": limit, "page": page}))
    if not isinstance(rows, list):
        raise FinderError("unavailable")
    return {"rows": rows, "parse": article}


async def record(request_json, requested):
    key, pin = _split(requested)
    item = await request_json(FIGSHARE_API + "/" + key + ("/versions/" + pin if pin else ""))
    citation = article(item, requested)
    reported = get(item, "authors")
    writers = reported if isinstance(reported, list) else []
    confidential, embargoed = truthy(get(item, "is_confidential")), truthy(get(item, "is_embargoed"))
    files = item["files"] if not confidential and not embargoed and isinstance(get(item, "files"), list) else None
    version = get(item, "version")

    def size(f):
        n = get(f, "size")
        return num(n) if is_safe_integer(n) and float(n) >= 0 else None
    return dict(citation,
                authors=[x for x in (clean(either(get(a, "full_name"), ""), 120) for a in writers[:30]) if x],
                authorCount=len(writers) if isinstance(reported, list) else None,
                version=num(version) if is_safe_integer(version) else None,
                modified=clean(either(get(item, "modified_date"), ""), 40) or None,
                license=clean(either(get(get(item, "license"), "name"), ""), 160) or None,
                summary=clean(either(get(item, "description"), ""), 1400) or None,
                fileCount=len(files) if files is not None else None,
                fileStatus=("confidential" if confidential else "embargoed" if embargoed else
                            "not reported" if files is None else "first 25" if len(files) > 25 else "reported"),
                files=[{"name": clean(either(get(f, "name"), ""), 220) or None, "size": size(f)} for f in (files or [])[:25]])


PROVIDER = {
    "key": "figshare", "name": "Figshare", "version": "1.1.3",
    "idHelp": "Use an article ID, a .v version suffix, a Figshare DOI or an unambiguous article link.",
    "origin": "https://api.figshare.com",
    "normalize": normalize, "search": search, "record": record,
}

def serve():
    serve_options(repository_options(PROVIDER))


if __name__ == "__main__":
    serve()
