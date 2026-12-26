#!/usr/bin/env python3
"""Finder for Internet Archive: a read-only MCP stdio server using only the Python standard library.

Public item search, metadata, file lists and checksums on archive.org. The only file it ever reads
is one public original, to compare its SHA-256. Nothing is saved.
https://archive.org/developers/md-read.html
"""
import asyncio
import datetime
import hashlib
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import (  # noqa: E402
    I, LANGUAGE_OPTION, REFRESH_OPTION, Client, FinderError, PublicError, RecordCache, _retry_ms, clean, form_encode, get,
    is_safe_integer, js_number, make_tool, now_ms, num, private_query, search_page, serve as serve_options, text_of,
    trim, validate)
import finder_core  # noqa: E402
from archive_text import TEXT as ARCHIVE_TEXT  # noqa: E402
from finder_text import TEXT, say  # noqa: E402

TEXT.update(ARCHIVE_TEXT)

ORIGIN = "https://archive.org"
MAX_FILE = 16 * 1024 * 1024
IDENTIFIER = r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}"
SOURCES = ("all", "original", "derivative", "metadata")
CHECKS = {"size": r"[0-9]{1,18}", "md5": "[0-9a-f]{32}", "sha1": "[0-9a-f]{40}"}


class Archive(Client):
    async def sha256(self, url):
        """Hash one file. Downloads may redirect, but only between archive.org servers."""
        deadline = time.monotonic() + 120
        for _ in range(4):
            u = urllib.parse.urlsplit(url)
            if u.scheme != "https" or not re.fullmatch(r"(?:[a-z0-9-]+\.)*archive\.org", u.netloc):
                raise FinderError("redirect")
            self.check_limit()
            try:
                response = await asyncio.to_thread(finder_core.fetch, url, deadline, "GET", None,
                                                   {"Accept": "*/*", "User-Agent": finder_core.USER_AGENT})
            except Exception:
                raise FinderError("network") from None
            if response.status in (301, 302, 303, 307, 308):
                response.close()
                url = urllib.parse.urljoin(url, response.headers.get("location", ""))
                continue
            if response.status != 200:
                response.close()
                if response.status in (429, 503):
                    self.pause_until = now_ms() + max(60000, _retry_ms(response.headers.get("retry-after")))
                    raise FinderError("busy")
                raise FinderError("unavailable" if response.status in (401, 403, 404, 410)
                                  else "http" + str(response.status))
            try:
                return await asyncio.to_thread(digest, response)
            except FinderError:
                raise
            except Exception:
                raise FinderError("network") from None
        raise FinderError("redirect")


def digest(response):
    seen, total = hashlib.sha256(), 0
    try:
        if js_number(response.headers.get("content-length")) > MAX_FILE:
            raise FinderError("large file")
        for chunk in response.chunks:
            total += len(chunk)
            if total > MAX_FILE:
                raise FinderError("large file")
            seen.update(chunk)
    finally:
        response.close()
    return seen.hexdigest(), total


client = Archive(ORIGIN, "internet_archive")
cache = RecordCache(max_entries=8, max_bytes=2 * 1024 * 1024)


def normalize(ident):
    found = re.fullmatch(r"(?:https://archive\.org/(?:details|metadata|download)/)?(" + IDENTIFIER + ")/?",
                         trim(ident) if isinstance(ident, str) else "")
    if not found:
        raise FinderError("invalid")
    return found.group(1)


def words(query):
    """Quoted phrases and plain words that must all match. Search operators are not passed on."""
    parts = [trim(re.sub(r'["\\]+', " ", a or b))
             for a, b in re.findall(r'"([^"]+)"|([^\s"]+)', query)]
    kept = [p for p in parts if re.search(r"\w", p) and not re.fullmatch("AND|OR|NOT", p)]
    if not kept:
        raise FinderError("invalid")
    return " AND ".join('"' + p + '"' for p in kept)


def texts(value, size=600):
    """Archive.org gives a repeated field as a list and a single one as a string."""
    return [t for t in (clean(text_of(v), size) for v in (value if isinstance(value, list) else [value])
                        if v is not None) if t]


def hit(row):
    ident, creators = normalize(get(row, "identifier")), texts(get(row, "creator"), 200)
    return {"id": ident, "title": " ".join(texts(get(row, "title"), 500)) or None,
            "url": ORIGIN + "/details/" + ident,
            "authors": creators[:10], "authorCount": len(creators) or None,
            "type": clean(get(row, "mediatype"), 40) or None, "published": (texts(get(row, "date"), 40) or [None])[0]}


async def item(ident, refresh):
    async def load():
        data = await client.request_json(ORIGIN + "/metadata/" + ident)
        # An unknown or withdrawn item is an empty object, not an HTTP error.
        if not isinstance(get(data, "metadata"), dict):
            raise FinderError("unavailable")
        if get(get(data, "metadata"), "identifier") != ident:
            raise FinderError("schema")
        return data
    client.check_limit()
    found = await cache.get(ident, load, refresh)
    return found["value"], found["lookup"]


def file_view(ident, row):
    size, private = text_of(get(row, "size")), text_of(get(row, "private")) == "true"
    name = get(row, "name")
    return {"name": name, "source": clean(get(row, "source"), 40) or None,
            "format": clean(get(row, "format"), 80) or None,
            "size": int(size) if re.fullmatch(CHECKS["size"], size) else None,
            "md5": clean(get(row, "md5"), 32) or None, "sha1": clean(get(row, "sha1"), 40) or None,
            "restricted": private, "url": None if private else download_url(ident, name)}


def download_url(ident, name):
    return ORIGIN + "/download/" + ident + "/" + urllib.parse.quote(name, safe="/")


def files_of(data, ident):
    rows = get(data, "files")
    return [file_view(ident, r) for r in (rows if isinstance(rows, list) else []) if isinstance(get(r, "name"), str)]


def expected_files(value):
    """Check the caller's manifest before any lookup."""
    if not isinstance(value, list) or not 1 <= len(value) <= 100:
        raise FinderError("invalid")
    seen = set()
    for row in value:
        name = get(row, "name")
        if (not isinstance(row, dict) or not isinstance(name, str) or not 0 < len(name) <= 500 or name in seen
                or not set(row) <= {"name", *CHECKS}):
            raise FinderError("invalid")
        seen.add(name)
        for key, pattern in CHECKS.items():
            if row.get(key) is not None and not (
                    is_safe_integer(row[key]) if key == "size" else isinstance(row[key], str)
                    and re.fullmatch(pattern, row[key], I)):
                raise FinderError("invalid")
    return value


def compare(expected, listed):
    listed = {f["name"]: f for f in listed}
    rows = []
    for want in expected:
        found = listed.pop(want["name"], None)
        if found is None:
            rows.append({"name": want["name"], "status": "missing", "compared": [], "differs": []})
            continue
        compared = [k for k in CHECKS if want.get(k) is not None and found[k] is not None]
        differs = [k for k in compared if text_of(want[k]).lower() != text_of(found[k]).lower()]
        rows.append({"name": want["name"], "compared": compared, "differs": differs,
                     "status": ("mismatch" if differs else "catalog_match" if set(compared) - {"size"}
                                else "unverified")})
    return {"files": rows, "extraCount": len(listed), "extraFiles": list(listed)[:50],
            "limitations": ["A catalog match means the listed checksums agree. It does not read the file.",
                            "A matching size alone proves nothing, so that file stays unverified.",
                            "Extra files can be thumbnails or metadata that Archive.org made."]}


ITEM = {"type": "string", "minLength": 1, "maxLength": 160,
        "description": "An item identifier or its archive.org/details link."}
TOOLS = [
    make_tool("archive_search", "Search Internet Archive",
              "Find public Internet Archive items. Every word or \"quoted phrase\" must match. "
              "Keep the same limit for later pages.", {
                  "query": {"type": "string", "minLength": 1, "maxLength": 200,
                            "description": "Public topic, author or quoted title. Never send private text, secrets or URLs."},
                  "collection": {"type": "string", "minLength": 1, "maxLength": 100,
                                 "description": "Only items in this collection identifier."},
                  "mediatype": {"type": "string", "description": "Only items of this type.", "enum": [
                      "texts", "data", "software", "audio", "movies", "image", "web", "collection"]},
                  "year_from": {"type": "integer", "minimum": 1000, "maximum": 2100, "description": "Earliest year."},
                  "year_to": {"type": "integer", "minimum": 1000, "maximum": 2100, "description": "Latest year."},
                  "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10, "description": "Results per page."},
                  "page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 1,
                           "description": "Page number. Keep the same words and limit."}}, ["query"]),
    make_tool("archive_inspect", "Read an Internet Archive item",
              "Read the public metadata of one item. Name the fields you need, or leave them out for all of them.", {
                  "identifier": ITEM, "refresh": REFRESH_OPTION,
                  "fields": {"type": "array", "maxItems": 40, "items": {"type": "string", "maxLength": 80},
                             "description": "Metadata fields, such as creator, date, licenseurl or rights."}}, ["identifier"]),
    make_tool("archive_files", "List the files of an Internet Archive item",
              "List file names, sizes, checksums and download links. No file is downloaded.", {
                  "identifier": ITEM, "refresh": REFRESH_OPTION,
                  "source": {"type": "string", "enum": list(SOURCES), "default": "all",
                             "description": "Which files to list, such as only the originals."},
                  "offset": {"type": "integer", "minimum": 0, "maximum": 100000, "default": 0,
                             "description": "Number of files to skip."},
                  "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 50,
                            "description": "Files per page."}}, ["identifier"]),
    make_tool("archive_compare", "Compare a file manifest with an Internet Archive item",
              "Compare your own list of file names, sizes and checksums with the ones the item lists.", {
                  "identifier": ITEM, "refresh": REFRESH_OPTION,
                  "expected": {"type": "array", "minItems": 1, "maxItems": 100, "description": "Your own list of files.", "items": {
                      "type": "object", "additionalProperties": False, "required": ["name"], "properties": {
                          "name": {"type": "string", "maxLength": 500}, "size": {"type": "integer", "minimum": 0},
                          "md5": {"type": "string"}, "sha1": {"type": "string"}}}}}, ["identifier", "expected"]),
    make_tool("archive_verify_file", "Verify one public file",
              "Read one public original file of up to 16 MiB and compare its SHA-256 with yours. The file is not saved.", {
                  "identifier": ITEM,
                  "name": {"type": "string", "minLength": 1, "maxLength": 500, "description": "The exact file name in the item."},
                  "sha256": {"type": "string", "minLength": 64, "maxLength": 64,
                             "description": "A SHA-256 you got from somewhere other than this item."}},
              ["identifier", "name", "sha256"]),
]
for _tool in TOOLS:
    _tool["inputSchema"]["properties"]["language"] = LANGUAGE_OPTION


async def archive_search(args):
    query, limit, page = trim(args["query"]), num(args.get("limit", 10)), num(args.get("page", 1))
    if private_query(query):
        raise FinderError("privateQuery")
    first, last = num(args.get("year_from", 1000)), num(args.get("year_to", 2100))
    if first > last:
        raise FinderError("invalid")
    parts = [words(query)]
    if "collection" in args:
        parts.append("collection:(" + normalize(args["collection"]) + ")")
    if "mediatype" in args:
        parts.append("mediatype:(" + args["mediatype"] + ")")
    if "year_from" in args or "year_to" in args:
        parts.append("year:[" + text_of(first) + " TO " + text_of(last) + "]")
    try:
        data = await client.request_json(ORIGIN + "/advancedsearch.php?" + form_encode(
            [("q", " AND ".join(parts))]
            + [("fl[]", f) for f in ("identifier", "title", "creator", "date", "mediatype")]
            + [("rows", text_of(limit)), ("page", text_of(page)), ("output", "json")]))
    except FinderError as error:
        raise FinderError("offline") if error.code == "unavailable" else error
    found = get(data, "response")
    return search_page({"rows": get(found, "docs"), "parse": hit, "total": get(found, "numFound")}, page, limit)


async def archive_inspect(args):
    fields = args.get("fields")
    if fields is not None and (not isinstance(fields, list) or len(fields) > 40 or not all(
            isinstance(f, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", f) for f in fields)):
        raise FinderError("invalid")
    data, lookup = await item(normalize(args["identifier"]), args.get("refresh"))
    raw = data["metadata"]
    values = {}
    for key in fields or list(raw)[:80]:
        found = texts(raw.get(key))
        values[key] = None if not found else found[0] if len(found) == 1 else found[:20]
    updated, count, size = get(data, "item_last_updated"), get(data, "files_count"), get(data, "item_size")
    record = dict(hit(raw), updated=(datetime.datetime.fromtimestamp(int(updated), datetime.timezone.utc).strftime(
                      "%Y-%m-%dT%H:%M:%SZ") if is_safe_integer(updated) and 0 < updated < 1e11 else None),
                  fileCount=num(count) if is_safe_integer(count) else None,
                  bytes=num(size) if is_safe_integer(size) else None,
                  restricted=texts(raw.get("access-restricted-item"))[:1] == ["true"], metadata=values)
    return {"record": record, "lookup": lookup}


async def archive_files(args):
    ident = normalize(args["identifier"])
    data, lookup = await item(ident, args.get("refresh"))
    source, offset, limit = args.get("source", "all"), num(args.get("offset", 0)), num(args.get("limit", 50))
    listed = [f for f in files_of(data, ident) if source in ("all", f["source"])]
    page = listed[offset:offset + limit]
    return {"identifier": ident, "source": source, "total": len(listed), "offset": offset, "count": len(page),
            "hasMore": offset + len(page) < len(listed), "files": page, "lookup": lookup}


async def archive_compare(args):
    ident, expected = normalize(args["identifier"]), expected_files(args["expected"])
    data, lookup = await item(ident, args.get("refresh"))
    return dict(compare(expected, files_of(data, ident)), identifier=ident, lookup=lookup)


async def archive_verify_file(args):
    ident, name, expected = normalize(args["identifier"]), args["name"], args["sha256"].lower()
    if not re.fullmatch("[0-9a-f]{64}", expected):
        raise FinderError("invalid")
    data, _ = await item(ident, True)
    found = next((f for f in files_of(data, ident) if f["name"] == name), None)
    if found is None or found["restricted"]:
        raise FinderError("unavailable")
    if found["source"] != "original":
        raise FinderError("not original")
    if found["size"] is not None and found["size"] > MAX_FILE:
        raise FinderError("large file")
    actual, size = await client.sha256(found["url"])
    return {"identifier": ident, "name": name, "bytes": size, "expectedSha256": expected, "actualSha256": actual,
            "match": actual == expected,
            "limitations": [say("A match shows this copy equals the file you hashed. "
                                "It does not show the content is correct.")]}


async def invoke(tool, args):
    validate(tool, args)
    return await globals()[tool["name"]](args)


MESSAGES = {
    "network": "Could not reach archive.org. Try later.",
    "redirect": "archive.org redirected the request somewhere unexpected. Nothing was followed.",
    "offline": "Internet Archive search is not available right now. This is not an empty result. Try later.",
    "format": "archive.org did not return readable data. Try later.",
    "busy": "archive.org is limiting requests. Stop here and wait before another lookup.",
    "privateQuery": "Use public keywords without credentials, email addresses or URLs. Use archive_inspect for an identifier.",
    "invalid": "Check the inputs: an item identifier or archive.org/details link, public keywords, simple field names, "
               "up to 100 expected files with unique names, and full MD5, SHA-1 or SHA-256 values.",
    "unavailable": "That public item or file could not be confirmed. Check the identifier and the exact file name.",
    "schema": "The archive.org response could not be verified. Open the item page to check it.",
    "too large": "This item's metadata is over the safe size limit. Open the item page instead.",
    "large file": "That file is over the 16 MiB limit for a check. Download it yourself and compare its SHA-256.",
    "not original": "Only files marked original can be checked. Archive.org makes the others itself.",
}


def error_message(error):
    code = "invalid" if isinstance(error, PublicError) else error.code if isinstance(error, FinderError) else None
    if code in MESSAGES:
        return say(MESSAGES[code])
    if code and re.fullmatch("http[45][0-9]{2}", code):
        return say("archive.org returned HTTP {status}. Try later.", status=code[4:])
    return say("Unexpected response. Nothing was confirmed.")


OPTIONS = {"serverInfo": {"name": "internet-archive-finder", "title": "Finder for Internet Archive",
                          "version": "0.1.0"},
           "tools": TOOLS, "invoke": invoke, "errorMessage": error_message}


def serve():
    serve_options(OPTIONS)


if __name__ == "__main__":
    serve()
