#!/usr/bin/env python3
"""Finder for Zenodo: a read-only MCP stdio server using only the Python standard library.

This file owns what is particular to Zenodo: its two metadata formats, versions, redirects, file lists and citation
exports, and a dispatcher that accepts a wider range of clients. The rest comes from scripts/finder_core.py.
Repository metadata is untrusted plain text. Never forward arbitrary upstream links.
"""
import asyncio
import email.utils
import math
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import finder_core  # noqa: E402
from finder_core import (  # noqa: E402
    DRAFT_CHANGES, I, INSTRUCTIONS, LANGUAGE_OPTION, MAX_ACTIVE, _MISSING, REFRESH_OPTION, _SPACES, VERSIONS,
    WS, as_float, bounded_json, compare_creators, ending, _error, fail, first, form_encode, from_u16, get,
    is_finite, is_number, is_safe_integer, js_number, keys, length, make_tool, now_ms, num, prepare_draft,
    private_query, PublicError, read_pair, RecordCache, research_brief, serve_async, tex, text_of, to_json,
    to_u16, TooLarge, trim, truthy, validate)
from finder_text import TEXT, choose as speak, say, spoken  # noqa: E402
from zenodo_text import TEXT as ZENODO_TEXT  # noqa: E402

TEXT.update(ZENODO_TEXT)

VERSION = "1.1.2"
SERVER_INFO = {"name": "finder-for-zenodo", "version": VERSION, "title": "Finder for Zenodo"}
BASE = "https://zenodo-finder.johnetordoff.chatgpt.site"
ZENODO = "https://zenodo.org/api/records"
HEADERS = {"Accept": "application/json", "User-Agent": "FinderForZenodo/" + VERSION + " (+" + BASE + "/support)"}
MAX_BODY = 8 * 1024 * 1024


class CitationUnavailable(ValueError):
    pass


# --- Zenodo metadata ----------------------------------------------------------
# Zenodo's legacy JSON and InvenioRDM's published record format.
def as_list(x):
    return x if isinstance(x, list) else []


def numeric_id(x):
    """Avoid converting arrays or rounded numbers into plausible release identifiers."""
    if isinstance(x, str) or is_safe_integer(x):
        s = text_of(x)
        return s if re.fullmatch("[1-9][0-9]{0,14}", s) else None
    return None


def count(x):
    if isinstance(x, str) and re.fullmatch("[0-9]+", x):
        x = int(x)
    return num(x) if is_safe_integer(x) and as_float(x) >= 0 else None


_ENTITIES = {"amp": "&", "apos": "'", "quot": '"', "nbsp": " ", "lt": "<", "gt": ">", "ndash": "–", "mdash": "—",
             "hellip": "…", "rsquo": "’", "lsquo": "‘", "ldquo": "“", "rdquo": "”"}


def _entity(m):
    key = m.group(1)
    if key[0] != "#":
        return _ENTITIES.get(key, m.group())
    n = int(key[2:], 16) if key[1] == "x" else int(key[1:])
    return to_u16(chr(n)) if 0 < n <= 0x10FFFF and not 0xD800 <= n <= 0xDFFF else " "


_SCRIPT = re.compile(r"<(script|style)\b[^>]{0,512}>[\s\S]*?(?:</\1[" + WS + r"]*>|\Z)", I)
_TAG = re.compile(r"<!--[\s\S]*?(?:-->|\Z)|</?[a-z][^<>]{0,1024}>", I)
_ENTITY = re.compile("&(#[0-9]{1,7}|#x[0-9a-fA-F]{1,6}|[a-z]{2,8});")
_PLAIN_CONTROLS = re.compile("[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")


def plain(value, maximum=180):
    """Untrusted metadata as one line of plain text, measured in UTF-16 units like the original."""
    if not isinstance(value, str) and not is_number(value):
        return None
    s = to_u16(text_of(value))[:maximum * 8]
    s = _TAG.sub(" ", _SCRIPT.sub(" ", s))
    s = _PLAIN_CONTROLS.sub(" ", _ENTITY.sub(_entity, s))
    s = trim(re.sub(" +([.,;!?])", r"\1", _SPACES.sub(" ", s)))
    if len(s) > maximum:
        s = re.sub("[\ud800-\udbff]\\Z", "", s[:maximum - 1]) + "…"
    return from_u16(s) or None


def label(x):
    return plain(first(get(get(x, "title"), "en"), get(x, "title")), 120) or plain(first(get(x, "id"), x), 100)


def doi(x):
    if not isinstance(x, str):
        return None
    d = re.sub(r"^(?:doi:[" + WS + r"]*|https?://(?:dx\.)?doi\.org/)", "", trim(x), count=1, flags=I)
    ok = re.fullmatch(r"10\.[0-9]{4,9}/[-A-Za-z0-9._;()/:+]{1,220}", d)
    return d if ok and not any(s in (".", "..") for s in d.split("/")) else None


def doi_link(d):
    return "https://doi.org/" + d if d else d


def creator(x):
    p = get(x, "person_or_org")
    p = p if truthy(p) else x
    name = plain(first(get(p, "name"), p))
    return name or ", ".join(s for s in (plain(get(p, "family_name"), 90), plain(get(p, "given_name"), 80)) if s)


RESTRICTED = ["embargoed", "closed", "restricted", "metadata-only", "metadata_only", "private", "hidden", "unavailable"]


def access_flag(x):
    return trim(x).lower() if isinstance(x, str) else None


def access_for(raw, metadata):
    access = get(raw, "access")
    if truthy(get(get(access, "embargo"), "active")):
        return "embargoed"
    flags = [access_flag(v) for v in (get(access, "files"), get(access, "status"), get(metadata, "access_right"),
                                      get(raw, "access_right"), access)]
    for s in RESTRICTED:
        if s in flags or access_flag(get(access, "record")) == s:
            return s
    if get(get(raw, "files"), "enabled") is False:
        return "metadata-only"
    return "open" if any(x in ("public", "open") for x in flags) else "unknown"


def file_restricted(item):
    access = get(item, "access")
    return (get(item, "hidden") is True or get(item, "restricted") is True or get(access, "hidden") is True
            or get(get(access, "embargo"), "active") is True
            or any(access_flag(x) in RESTRICTED for x in (access, get(access, "files"), get(access, "status"),
                                                           get(item, "access_right"))))


_BAD_NAME = re.compile("[\\\\<>\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]")


def _quote(part):
    out = urllib.parse.quote(part, safe="-_.~!'()*")
    return re.sub("[!'()*]", lambda m: "%" + format(ord(m.group()), "x"), out)


def manifest(raw, record_id, access, detailed):
    f = get(raw, "files")
    visible = access == "open" and get(f, "enabled") is not False
    entries = f if isinstance(f, list) else get(f, "entries")
    items = entries if visible and isinstance(entries, (dict, list)) else None
    names = keys(items) if isinstance(items, dict) else None
    item_count = len(names) if names is not None else len(items) if items is not None else None
    file_count = 0 if get(f, "enabled") is False else first(count(get(f, "count")), item_count)
    if not detailed:
        return {"fileCount": file_count}
    total = first(count(get(f, "total_bytes")), 0 if file_count == 0 else None)
    files, byte_sum = [], 0
    for i in range(item_count or 0):
        item = items[names[i] if names is not None else i]
        size = count(first(get(item, "size"), get(item, "filesize")))
        if byte_sum is not None:
            byte_sum = None if size is None else count(byte_sum + size)
        if len(files) >= 30 or not isinstance(item, dict) or file_restricted(item):
            continue
        name = first(get(item, "key"), get(item, "filename"), get(item, "name"), names[i] if names is not None else None)
        if (not isinstance(name, str) or not name or length(name) > 255
                or any(not part or part in (".", "..") or re.search("%(?:2e|2f|5c)", part, I) for part in name.split("/"))
                or _BAD_NAME.search(name)):
            continue
        encoded = "/".join(_quote(part) for part in name.split("/"))
        files.append({"name": name, "size": size, "checksum": plain(get(item, "checksum"), 150),
                      "url": "https://zenodo.org/records/" + record_id + "/files/" + encoded + "?download=1"})
    if items is not None and item_count == file_count and total is None:
        total = byte_sum
    return {"fileCount": file_count, "totalBytes": total, "files": files,
            "filesTruncated": visible and (len(files) != file_count or (items is not None and len(files) != item_count))}


def record_view(raw, detailed=False):
    record_id = numeric_id(first(get(raw, "id"), get(raw, "recid")))
    if not record_id:
        raise TypeError("Invalid Zenodo record ID.")
    m = first(get(raw, "metadata"), {})
    people = first(get(m, "creators"), get(raw, "creators"))
    creators = as_list(people)
    access = access_for(raw, m)
    rights = [s for s in (plain(get(x, "id"), 80) or label(x) for x in as_list(get(m, "rights"))[:5]) if s]
    concept_doi = doi(get(raw, "conceptdoi")) or doi(get(get(get(get(raw, "parent"), "pids"), "doi"), "identifier"))
    this_doi = (doi(get(raw, "doi")) or doi(get(get(get(raw, "pids"), "doi"), "identifier")) or doi(get(m, "doi")))
    size = 1000 if detailed else 260
    summary = 3000 if detailed else 240
    view = {
        "id": record_id, "title": plain(get(m, "title"), size) or plain(get(raw, "title"), size),
        "creators": [c for c in map(creator, creators[:30 if detailed else 5]) if c],
        "creatorCount": len(creators) if isinstance(people, list) else None,
        "date": plain(get(m, "publication_date"), 40) or plain(get(raw, "publication_date"), 40),
        "type": label(get(m, "resource_type")) or plain(first(get(get(m, "resource_type"), "type"), get(m, "upload_type")), 80),
        "version": plain(get(m, "version"), 80),
        "doi": this_doi if this_doi and this_doi.lower() != (concept_doi.lower() if concept_doi else None) else None,
        "url": "https://zenodo.org/records/" + record_id, "access": access,
        "license": plain(get(get(m, "license"), "id"), 80) or label(get(m, "license")) or ", ".join(rights) or None,
        "description": plain(get(m, "description"), summary) or plain(get(raw, "description"), summary),
        "conceptDoi": concept_doi, "conceptId": numeric_id(first(get(raw, "conceptrecid"), get(get(raw, "parent"), "id"))),
    }
    view.update(manifest(raw, record_id, access, detailed))
    if detailed:
        tags = [plain(first(get(x, "subject"), get(x, "term"), x), 100)
                for x in as_list(get(m, "keywords"))[:30] + as_list(get(m, "subjects"))[:30]]
        relation = get(get(get(raw, "relations"), "version"), 0)
        latest_id = numeric_id(get(get(relation, "last_child"), "pid_value"))
        links, versions = get(raw, "links"), get(raw, "versions")
        if latest_id:
            latest = "https://zenodo.org/records/" + latest_id
        elif truthy(get(links, "latest_html")) or truthy(get(links, "latest")) or truthy(versions):
            latest = view["url"] + "/latest"
        else:
            latest = None
        index = count(get(versions, "index"))
        if index is None and count(get(relation, "index")) is not None:
            index = count(get(relation, "index")) + 1
        is_latest = get(versions, "is_latest")
        if not isinstance(is_latest, bool):
            is_latest = get(relation, "is_last") if isinstance(get(relation, "is_last"), bool) else None
        view.update({
            "publisher": plain(get(m, "publisher")), "keywords": list(dict.fromkeys(t for t in tags if t))[:30],
            "doiUrl": doi_link(view["doi"]), "conceptDoiUrl": doi_link(concept_doi), "latestUrl": latest,
            "versionIndex": index, "isLatest": is_latest})
    return view


def apa_name(row):
    name = row["name"]
    if row["org"] or "," not in name:
        return name
    family, *rest = [trim(x) for x in name.split(",")]
    if not rest or not rest[0] or len(rest) > 1:
        return name
    initials = " ".join("-".join(part[0].upper() + "." for part in word.split("-") if part)
                        for word in re.split("[" + WS + "]+", rest[0]))
    return family + ", " + initials


def citation_fields(raw, v):
    """Cite the version's DOI. A concept DOI can point to different data over time."""
    creators = as_list(first(get(get(raw, "metadata"), "creators"), get(raw, "creators")))

    def row(x):
        return {"name": creator(x), "org": get(get(x, "person_or_org"), "type") == "organizational"}
    rows = [row(x) for x in creators[:100]]
    # APA uses the actual final author, including for lists too long to export.
    last = row(creators[-1]) if len(creators) > 100 else (rows[-1] if rows else None)
    year = re.match("[0-9]{4}", v["date"]) if v["date"] else None
    return {"v": v, "names": [r for r in rows if r["name"]], "last": last, "creatorCount": len(creators),
            "year": year.group() if year else None, "title": v["title"] or "[Zenodo record " + v["id"] + "]",
            "publisher": v["publisher"] or "Zenodo", "link": v["doiUrl"] or v["url"],
            "kind": v["type"].lower() if v["type"] else ""}


def format_citation(c, fmt):
    v, names, last, title, publisher, link, kind = (c["v"], c["names"], c["last"], c["title"], c["publisher"],
                                                    c["link"], c["kind"])
    if fmt == "apa":
        kind_label = "Data set" if kind == "dataset" else "Computer software" if kind == "software" else v["type"]
        shorten = len(names) > 20 and last and last["name"]
        people = [apa_name(r) for r in (names[:19] if shorten else names)]
        if shorten:
            authors = ", ".join(people) + ", … " + apa_name(last)
        elif len(people) > 1:
            authors = ", ".join(people[:-1]) + ", & " + people[-1]
        else:
            authors = people[0] if people else None
        work = ending(title + (" (Version " + v["version"] + ")" if v["version"] else "")
                      + (" [" + kind_label + "]" if kind_label else ""))
        date = "(" + (c["year"] or "n.d.") + ")."
        return " ".join([ending(authors) + " " + date + " " + work if authors else work + " " + date,
                         ending(publisher), link])
    # Avoid producing a silently incomplete export for exceptionally large author lists.
    if not v["title"] or not names or len(names) != min(c["creatorCount"], 100):
        raise CitationUnavailable("The title or creator list is incomplete. Verify the source at {url}")
    if c["creatorCount"] > 100:
        raise CitationUnavailable("Over 100 creators. Download the full citation from {url}")
    if fmt == "bibtex":
        fields = [("title", "{" + tex(title) + "}"),
                  ("author", " and ".join("{" + tex(r["name"]) + "}" if r["org"] or "," not in r["name"] else tex(r["name"])
                                          for r in names)),
                  ("year", c["year"]), ("publisher", tex(publisher)), ("version", v["version"] and tex(v["version"])),
                  ("doi", v["doi"] and tex(v["doi"])), ("url", tex(link))]
        return "@misc{zenodo_" + v["id"] + ",\n" + ",\n".join("  " + k + " = {" + x + "}" for k, x in fields if x) + "\n}"
    if fmt == "ris":
        ris_type = {"dataset": "DATA", "software": "COMP", "journal article": "JOUR", "book": "BOOK", "report": "RPRT"}.get(kind, "GEN")
        rows = (["TY  - " + ris_type, "TI  - " + title] + ["AU  - " + r["name"] for r in names]
                + [c["year"] and "PY  - " + c["year"], "PB  - " + publisher, v["version"] and "ET  - " + v["version"],
                   v["doi"] and "DO  - " + v["doi"], "UR  - " + link, "ER  - "])
        return "\r\n".join(r for r in rows if r)
    raise TypeError("Choose apa, bibtex, or ris.")


def citation(raw, fmt="apa", v=None):
    return format_citation(citation_fields(raw, v or record_view(raw, True)), fmt)


# --- Tools --------------------------------------------------------------------
REF = {"type": "string", "maxLength": 140, "minLength": 1,
       "description": "Production Zenodo record number, Zenodo record URL or 10.5281/zenodo.N DOI. Use a specific release for reproducible citations."}


def choose(values, description):
    return {"type": "string", "enum": values, "description": description}


TOOLS = [
    make_tool("search_zenodo", "Search Zenodo", "Find public Zenodo research by topic, author or title. Returns compact metadata and links. Use public search terms only, without confidential information.", {
        "query": {"type": "string", "minLength": 1, "maxLength": 200, "description": "Plain keywords, author name or title. Search phrases may use double quotes."},
        "type": choose(["dataset", "software", "publication", "poster", "presentation", "image", "video", "other"],
                       "Only this kind of record."),
        "sort": choose(["bestmatch", "mostrecent"], "Best match first, or newest first."),
        "limit": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5, "description": "Results per page."},
        "page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 1, "description": "Page number. Keep the same words and limit."},
        "all_versions": {"type": "boolean", "default": False, "description": "Include earlier releases alongside the latest."},
    }, ["query"]),
    make_tool("inspect_zenodo_record", "Check a Zenodo record", "Check an exact record’s version, DOI, license, access, citation completeness, and public file manifest with reported checksums. No file contents are read.", {"record": REF, "refresh": REFRESH_OPTION}, ["record"]),
    make_tool("cite_zenodo_record", "Cite a Zenodo release", "Create a version-specific APA-style, BibTeX or RIS citation from published metadata, with a warning if the DOI or authors are absent.", {"record": REF, "format": choose(["apa", "bibtex", "ris"], "Citation format."), "refresh": REFRESH_OPTION}, ["record", "format"]),
    make_tool("research_brief_zenodo", "Prepare a Zenodo evidence brief", "Return a citation-ready summary, reported access, missing metadata and version checks for a public release. No files are read.", {"record": REF, "refresh": REFRESH_OPTION}, ["record"]),
    make_tool("compare_zenodo_records", "Compare two Zenodo releases", "Compare two public records in the supplied order. Identify a shared version family, changed metadata, and files added, removed or changed based on reported checksums. Does not download the files.", {"first": REF, "second": REF, "refresh": REFRESH_OPTION}, ["first", "second"]),
    make_tool("edit_draft_zenodo", "Edit a local Zenodo research draft", "Preview citation or note edits without writing to the repository. Return APA-style, BibTeX and RIS drafts when attribution is complete. Preserve the source record and DOI.", {"record": REF, "changes": DRAFT_CHANGES, "refresh": REFRESH_OPTION}, ["record", "changes"]),
]
for _tool in TOOLS:
    _tool["inputSchema"]["properties"]["language"] = LANGUAGE_OPTION
TOOLS_BY_NAME = {t["name"]: t for t in TOOLS}

_RECORD = re.compile(r"(?:(?:https?://(?:www\.)?zenodo\.org/(?:api/)?records?/)|(?:(?:https?://(?:(?:dx\.)?doi\.org|(?:www\.)?zenodo\.org/doi)/|doi:["
                     + WS + r"]*)?10\.5281/zenodo\.))?([1-9][0-9]{0,14})/?", I)


def record_id(text):
    m = _RECORD.fullmatch(trim(text))
    if not m:
        fail("Use a numeric Zenodo record ID, a zenodo.org/records/ URL without parameters, or a 10.5281/zenodo.N DOI.")
    return m.group(1)


# --- Transport ----------------------------------------------------------------
def fetch(url, deadline):
    return finder_core.fetch(url, deadline, headers=HEADERS)


resume_at = 0


def throttle(headers):
    global resume_at
    ra, reset = headers.get("retry-after"), js_number(headers.get("x-ratelimit-reset"))
    now = now_ms()
    if ra and re.fullmatch("[0-9]+", ra):
        wait = now + int(ra) * 1000
    else:
        try:
            wait = int(email.utils.parsedate_to_datetime(ra or "").timestamp() * 1000)
        except (TypeError, ValueError, OverflowError, IndexError):
            wait = 0
    until = max(wait, reset * 1000 if math.isfinite(reset) else 0)
    resume_at = max(resume_at, until if until > now else now + 60000)


def check_limit():
    now = now_ms()
    if resume_at > now:
        fail(say("Zenodo rate limit reached. Wait at least {seconds} seconds before trying again.",
                 seconds=math.ceil((resume_at - now) / 1000)))


def _redirect_target(location, base):
    location = re.sub("[\t\n\r]", "", location).replace("\\", "/")
    target = urllib.parse.urlsplit(urllib.parse.urljoin(base, location))
    try:
        port = target.port
    except ValueError:
        return None
    origin = target.scheme.lower() + "://" + (target.hostname or "") + ("" if port in (None, 443) else ":" + str(port))
    if (origin != "https://zenodo.org" or not re.fullmatch("/api/records/[1-9][0-9]{0,14}/?", target.path)
            or target.query or target.fragment or target.username or target.password):
        return None
    return "https://zenodo.org" + target.path


def _timed_out(error):
    return isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError)


# Zenodo usually answers within two seconds but can stall for half a minute.
# Repeat timed-out reads within a common 60-second client limit. Never repeat
# a refusal or an error response.
WAITS = (12, 15, 20)


async def read_url(url):
    for i, wait in enumerate(WAITS):
        try:
            return await asyncio.to_thread(fetch, url, time.monotonic() + wait)
        except Exception as e:
            if not _timed_out(e) or i == len(WAITS) - 1:
                raise
        check_limit()


async def from_zenodo(path):
    check_limit()
    try:
        r = await read_url(ZENODO + path)
        # Follow only the repository's redirect from a concept to a concrete version.
        if r.status in (301, 302, 303, 307, 308):
            r.close()
            if r.headers.get("x-ratelimit-remaining") == "0":
                throttle(r.headers)
                check_limit()
            location = trim(r.headers.get("location") or "")
            target = _redirect_target(location, ZENODO + path) if location and path.startswith("/") else None
            if not target:
                fail("Zenodo returned a redirect. Use the numeric ID of a specific published version.")
            r = await asyncio.to_thread(fetch, target, time.monotonic() + 9)
        if r.status in (429, 503) or r.headers.get("x-ratelimit-remaining") == "0":
            throttle(r.headers)
        if r.status in (429, 503):
            check_limit()
        if r.status in (404, 410):
            fail("Zenodo did not find a public record at that ID. Check the version number or use a published record link.")
        if r.status in (400, 422):
            fail("Zenodo rejected this request. Try simpler keywords or a specific record number.")
        if r.status in (401, 403):
            fail("Zenodo denied access to the request. No private data was retrieved.")
        if not 200 <= r.status <= 299:
            fail(say("Zenodo returned HTTP {status}. Try again later.", status=r.status))
        data = await asyncio.to_thread(bounded_json, r, MAX_BODY)
        if not isinstance(data, (dict, list)):
            fail("Unexpected Zenodo response. Please try again.")
        return data
    except PublicError:
        raise
    except TooLarge:
        fail("This record is too large to display. Open it directly in Zenodo.")
    except Exception as e:
        fail("Zenodo is responding very slowly right now and timed out. Wait a minute, then try again." if _timed_out(e) else
             "Zenodo could not be reached or returned an unreadable response. Please try again later.")


async def get_record(rid):
    raw = await from_zenodo("/" + rid)
    release = numeric_id(first(get(raw, "id"), get(raw, "recid")))
    concept = numeric_id(first(get(raw, "conceptrecid"), get(get(raw, "parent"), "id")))
    if not release or not isinstance(get(raw, "metadata"), dict) or (release != rid and concept != rid):
        fail("The returned record did not match the requested Zenodo identifier.")
    return raw


def checks(v, rid):
    findings = []
    if rid != v["id"]:
        findings.append(say("The concept identifier resolved to record {id}. "
                            "Use the release DOI or this record link for reproducibility.", id=v["id"]))
    if v["isLatest"] is False:
        findings.append(say("A newer version exists. This result describes the requested release."))
    if not v["doi"]:
        findings.append(say("No release DOI available. Use the exact record URL."))
    elif v["conceptDoi"]:
        findings.append(say("Cite {doi} for this release. The family DOI {concept} can resolve to a different release later.",
                            doi=v["doi"], concept=v["conceptDoi"]))
    if not v["creators"]:
        findings.append(say("Creator metadata is missing."))
    elif v["creatorCount"] is not None and v["creatorCount"] > len(v["creators"]):
        findings.append(say("Only part of the creator list is displayed. Check all names against the source before citing."))
    if not v["title"]:
        findings.append(say("Title missing."))
    if not v["date"]:
        findings.append(say("Publication date missing."))
    if not v["license"]:
        findings.append(say("No license identified. Verify reuse terms with the source."))
    if v["access"] != "open":
        findings.append(say("File access is {access}. Only public metadata was used.", access=v["access"]))
    if v["filesTruncated"]:
        findings.append(say("The file list is partial. Check the record for the complete manifest."))
    if any(not f["checksum"] for f in v["files"]):
        findings.append(say("Some files lack reported checksums."))
    return findings


def brief(v):
    return {k: v[k] for k in ("id", "title", "version", "date", "doi", "conceptDoi", "url", "license", "access", "fileCount")}


def diff_files(a, b):
    out = {"added": [], "removed": [], "changed": [], "matching": [], "unknown": [], "note": ""}
    if any(v["access"] != "open" or v["filesTruncated"] or len(v["files"]) != v["fileCount"]
           or len({f["name"] for f in v["files"]}) != len(v["files"]) for v in (a, b)):
        out["note"] = say("One or both file lists are incomplete or unavailable. No file differences inferred.")
        return out
    prior, after = {f["name"]: f for f in a["files"]}, {f["name"]: f for f in b["files"]}

    def parsed(s):
        return re.fullmatch("([a-z0-9-]+):([a-f0-9]+)", trim(s).lower()) if isinstance(s, str) else None
    for name, f in prior.items():
        n = after.get(name)
        if not n:
            out["removed"].append(name)
            continue
        left, right = parsed(f["checksum"]), parsed(n["checksum"])
        if f["size"] is not None and n["size"] is not None and f["size"] != n["size"]:
            out["changed"].append(name)
        elif not left or not right or left.group(1) != right.group(1):
            out["unknown"].append(name)
        else:
            out["matching" if left.group(2) == right.group(2) else "changed"].append(name)
    out["added"] += [name for name in after if name not in prior]
    out["note"] = say("Compared by filename, reported byte size and checksum, without downloading files. "
                      "A rename appears as removal and addition.")
    return out


def compare(a, b):
    by_id = a["conceptId"] == b["conceptId"] if a["conceptId"] and b["conceptId"] else None
    by_doi = a["conceptDoi"].lower() == b["conceptDoi"].lower() if a["conceptDoi"] and b["conceptDoi"] else None
    conflict = by_id is not None and by_doi is not None and by_id != by_doi
    shared = None if conflict else first(by_id, by_doi)
    relationship = ("Both identifiers resolve to the same release." if a["id"] == b["id"] else
                    "Same Zenodo version family." if shared is True else
                    "Different Zenodo version families." if shared is False else "Version relationship unconfirmed.")
    fields = ["title", "date", "type", "creatorCount", "publisher", "version", "doi", "license", "access", "fileCount", "totalBytes"]
    changes = [{"field": k, "first": a.get(k), "second": b.get(k)} for k in fields if a.get(k) != b.get(k)]
    creators, warnings = compare_creators(a, b), []
    if creators["status"] == "different_reported_value":
        changes.append(creators)
    if creators["status"] == "unknown":
        warnings.append(say("Creator information is incomplete. Verify the author lists at the source."))
    if conflict:
        warnings.append(say("The concept identifiers and DOIs disagree. Verify each release at the source."))
    return {"first": brief(a), "second": brief(b), "relationship": say(relationship), "changes": changes,
            "warnings": warnings, "files": diff_files(a, b)}


CACHE = RecordCache()


async def read_record(rid, refresh=False):
    check_limit()

    async def load():
        raw = await get_record(rid)
        view = record_view(raw, True)
        fields, exports = citation_fields(raw, view), {}
        for fmt in ("apa", "bibtex", "ris"):
            try:
                exports[fmt] = {"citation": format_citation(fields, fmt)}
            except CitationUnavailable as e:
                exports[fmt] = {"error": str(e)}
            except Exception:
                exports[fmt] = {"error": "Citation metadata could not be prepared."}
        return {"view": view, "exports": exports}
    return await CACHE.get(rid, load, refresh)


def run_tool(name, args):
    """Run one tool call to completion, for scripts and tests."""
    tool = TOOLS_BY_NAME.get(name)
    if not tool:
        fail("Unknown tool.")
    return asyncio.run(invoke(tool, args))


async def invoke(tool, args):
    validate(tool, args)
    name = tool["name"]
    if name == "search_zenodo":
        limit, page = num(args.get("limit", 5)), num(args.get("page", 1))
        q = trim(args["query"])
        if private_query(q):
            fail("Use public keywords without credentials, email addresses or URLs. To look up a Zenodo link, use the record tool.")
        pairs = [("q", q), ("size", text_of(limit)), ("page", text_of(page)), ("sort", args.get("sort", "bestmatch")),
                 ("all_versions", text_of(args.get("all_versions", False)))]
        if truthy(args.get("type")):
            pairs.append(("type", args["type"]))
        params = form_encode(pairs)
        data = await from_zenodo("?" + params)
        hits = get(get(data, "hits"), "hits")
        if not isinstance(hits, list):
            fail("Zenodo did not return a usable result list.")
        rows, records = hits[:limit], []
        for raw in rows:
            if not numeric_id(first(get(raw, "id"), get(raw, "recid"))):
                continue
            view = record_view(raw)
            if view["title"]:
                records.append(view)
        omitted = len(rows) - len(records)
        if omitted and not records:
            fail("Zenodo returned no usable record identifiers and titles. Try another page or check the source.")
        warnings = ["Skipped " + str(omitted) + " result(s) without a usable release identifier or title."] if omitted else []
        reported = get(data["hits"], "total")
        total = count(first(get(reported, "value"), reported))
        relation = get(reported, "relation")
        relation = relation if relation in ("eq", "gte") and isinstance(relation, str) else None
        # Lower bounds may prove a next page, but cannot establish the last page.
        exact = relation == "eq" or (relation is None and not isinstance(reported, (dict, list)) and reported is not None)
        if truthy(get(get(data, "links"), "next")) or (total is not None and page * limit < total):
            more = True
        else:
            more = False if total is not None and exact else None
        return {"records": records, "count": len(records), "omittedCount": omitted, "warnings": warnings, "hasMore": more,
                "total": total, "totalRelation": relation, "page": page, "limit": limit,
                "source": "https://zenodo.org/search?" + params}
    if name == "compare_zenodo_records":
        a, b, lookup = await read_pair(args, record_id, read_record)
        return dict(compare(a["view"], b["view"]), lookup=lookup)
    draft = None
    if name == "edit_draft_zenodo":
        try:
            draft = prepare_draft(args["changes"])
        except Exception:
            fail("Use public text in editable draft fields only. Remove credentials, signed links and email addresses. DOI, source, access and license are immutable.")
    rid = record_id(args["record"])
    hit = await read_record(rid, args.get("refresh", False))
    v = hit["value"]["view"]
    if name == "inspect_zenodo_record":
        return {"record": v, "checks": checks(v, rid), "lookup": hit["lookup"]}
    if name == "research_brief_zenodo":
        return dict(research_brief(v, "Zenodo"), conceptDoi=v["conceptDoi"], checks=checks(v, rid), lookup=hit["lookup"])
    if name == "edit_draft_zenodo":
        return dict(draft(v, "Zenodo"), conceptDoi=v["conceptDoi"], checks=checks(v, rid), lookup=hit["lookup"])
    exported = hit["value"]["exports"][args["format"]]
    if "error" in exported:
        fail(say(exported["error"], url=v["url"]))
    return {"citation": exported["citation"], "format": args["format"], "record": brief(v), "checks": checks(v, rid),
            "lookup": hit["lookup"]}


def error_message(error):
    return say(str(error) if isinstance(error, PublicError) else
               "Zenodo returned unexpected metadata. Check the source record directly.")


# --- JSON-RPC over stdio ------------------------------------------------------


async def dispatch(message):
    is_object = isinstance(message, dict)
    method = message.get("method") if is_object else None
    params = message.get("params", {}) if is_object else {}
    rid = message.get("id", _MISSING) if is_object else _MISSING
    valid = is_object and message.get("jsonrpc") == "2.0" and isinstance(message.get("jsonrpc"), str) and isinstance(method, str)
    # Zenodo predates the other Finders and accepts a wider range of clients.
    if not valid or (rid is not _MISSING and not isinstance(rid, str) and not is_finite(rid)):
        return _error(None, -32600, "Invalid JSON-RPC request.")
    if rid is _MISSING:
        return None
    # MCP 2026-07-28 is stateless: use the version on each request.
    version = get(get(params, "_meta"), "io.modelcontextprotocol/protocolVersion")
    modern = method == "server/discover" or (isinstance(version, str) and version == VERSIONS[0])
    cacheable = method in ("server/discover", "tools/list", "resources/list", "resources/templates/list", "prompts/list")

    def reply(result):
        if modern:
            wrapped = {"resultType": "complete"}
            if cacheable:
                wrapped.update(ttlMs=0, cacheScope="private")
            wrapped["_meta"] = {"io.modelcontextprotocol/serverInfo": SERVER_INFO}
            result = dict(wrapped, **result)
        return {"jsonrpc": "2.0", "id": rid, "result": result}
    info = {"capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}
    if method == "server/discover":
        return reply(dict({"supportedVersions": VERSIONS}, **info))
    if method == "initialize":
        requested = get(params, "protocolVersion")
        chosen = requested if isinstance(requested, str) and requested in VERSIONS else "2025-11-25"
        return reply(dict({"protocolVersion": chosen}, **info, instructions=INSTRUCTIONS))
    if method == "ping":
        return reply({})
    if method == "tools/list":
        return reply({"tools": TOOLS})
    if method == "tools/call":
        name = get(params, "name")
        tool = TOOLS_BY_NAME.get(name) if isinstance(name, str) else None
        if not tool:
            return _error(rid, -32602, "Unknown tool.")
        arguments = params.get("arguments", _MISSING)
        asked = get(arguments, "language")
        speak(asked)
        try:
            data = await invoke(tool, arguments)
            if asked is not None:
                data = dict(data, **spoken())
            return reply({"content": [{"type": "text", "text": to_json(data)}], "structuredContent": data})
        except Exception as e:
            return reply({"isError": True, "content": [{"type": "text", "text": error_message(e)}]})
    if method == "resources/list":
        return reply({"resources": []})
    if method == "resources/templates/list":
        return reply({"resourceTemplates": []})
    if method == "prompts/list":
        return reply({"prompts": []})
    return _error(rid, -32601, "Method not found.")


def serve(stdin=None, stdout=None, max_active=MAX_ACTIVE):
    # Look the dispatcher up on each request.
    options = {"dispatch": lambda message: dispatch(message)}
    asyncio.run(serve_async(options, stdin or sys.stdin.buffer, stdout or sys.stdout.buffer, max_active))


if __name__ == "__main__":
    serve()
