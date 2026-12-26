"""Check one public record by its exact ID at Zenodo, Figshare, Harvard Dataverse, Crossref or DataCite.

It never opens a pasted address, a link from a record or a file. finder.mjs does the same work in the browser, and a test
compares the two.
"""
import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from screening import WHITE, regex, trim

MAXIMUM = 2 * 1024 * 1024
DOI = regex(r"10\.\d{4,9}/[a-z0-9._;()+/-]{1,210}")
DOI_START = regex(r"(?:doi:\s*|https://(?:dx\.)?doi\.org/)")
OSF = regex(r"(?:https://osf\.io/(?:registrations/|(?:registries|preprints)/[a-z0-9_-]+/)?|10\.\d{4,9}/osf\.io/)?"
            r"([a-z0-9]{5,12}(?:_v[1-9]\d{0,5})?)/?")
ZENODO = regex(r"(?:zenodo:|https://zenodo\.org/records?/)([1-9]\d{0,14})/?")
FIGSHARE = (regex(r"figshare:([1-9]\d{0,14})(?:\.v([1-9]\d{0,5}))?"),
            regex(r"https://figshare\.com/articles/(?:[a-z_]+/[a-z0-9_-]+/)?([1-9]\d{0,14})(?:/([1-9]\d{0,5}))?/?"))
HIDDEN = regex(r"(?:draft|private|deleted|withdrawn|unpublished)")
JSON_TYPE = regex(r"application/(?:[\w.+-]+\+)?json(?:;.*)?")
holds = {}  # When a source asked to wait, no request goes there until this time.


class RecordError(Exception):
    """A lookup that failed. paused is true when the source asked to wait, and status is its HTTP status."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status, self.paused = status, status in (429, 503)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


open_url = build_opener(_NoRedirect()).open


def need(condition):
    if not condition:
        raise RecordError("Cannot verify this public record and version.")


def get(item, *path):
    """The value at the end of a path of keys and indexes, or None."""
    for key in path:
        try:
            item = item[key] if isinstance(item, dict if isinstance(key, str) else list) else None
        except (KeyError, IndexError):
            return None
    return item


def items(value):
    return value[:50] if isinstance(value, list) else []


def clean_doi(value):
    if not isinstance(value, str) or len(value) > 260:
        return ""
    found = trim(value)
    start = DOI_START.match(found)
    found = found[start.end():] if start else found
    return found if DOI.fullmatch(found) and not {"", ".", ".."} & set(found.split("/")) else ""


def osf_id(value):
    found = isinstance(value, str) and OSF.fullmatch(value)
    return found[1].lower() if found else None


def route(ref):
    """The source, the ID, the fixed address to read and the version, if the reference names one."""
    if isinstance(ref, str) and len(ref) <= 320 and not re.search(r"[\x00-\x1f\x7f]", ref):
        text = trim(ref)
        zenodo = ZENODO.fullmatch(text)
        if zenodo:
            return "Zenodo", zenodo[1], "https://zenodo.org/api/records/" + zenodo[1], None
        figshare = FIGSHARE[0].fullmatch(text) or FIGSHARE[1].fullmatch(text)
        if figshare:
            rid, version = figshare.groups()
            return ("Figshare", rid, f"https://api.figshare.com/v2/articles/{rid}" + (f"/versions/{version}" if version else ""),
                    version)
        prefix, _, rest = text.partition(":")
        prefix = prefix.lower() if prefix.lower() in ("dataverse", "crossref", "datacite") else ""
        doi = clean_doi(rest if prefix else text)
        if doi and prefix == "dataverse":
            return ("Harvard Dataverse", doi, "https://dataverse.harvard.edu/api/datasets/:persistentId/versions/"
                    ":latest-published?persistentId=" + quote("doi:" + doi, safe="-_.!~*'()"), None)
        if doi and prefix == "crossref":
            return "Crossref", doi, "https://api.crossref.org/works/" + doi, None
        if doi:
            return "DataCite", doi, "https://api.datacite.org/dois/" + doi, None
    raise RecordError("Use zenodo:ID, figshare:ID, dataverse:DOI, crossref:DOI or a public DataCite DOI.")


def _wait(value):
    """Seconds that a Retry-After header asks for."""
    if re.fullmatch(r"[0-9]{1,9}", value or ""):
        return int(value)
    try:
        return math.ceil(parsedate_to_datetime(value).timestamp() - time.time())
    except (TypeError, ValueError, OverflowError):
        return 0


def read(source, url):
    """One JSON reply of at most 2 MB, with no redirect and no second try."""
    status = None
    try:
        if time.time() < holds.get(source, 0):
            status = 429
            raise ValueError
        with open_url(Request(url, headers={"Accept": "application/json"}), timeout=10) as reply:
            status = reply.status
            if (status != 200 or int(reply.headers.get("Content-Length") or 0) > MAXIMUM
                    or not JSON_TYPE.fullmatch(reply.headers.get("Content-Type") or "")):
                raise ValueError
            body = reply.read(MAXIMUM + 1)
        if len(body) > MAXIMUM:
            raise ValueError
        return json.loads(body.decode("utf-8-sig"))
    except HTTPError as error:
        status = error.code
        error.close()
        if status in (429, 503):
            holds[source] = time.time() + max(60, _wait((error.headers or {}).get("Retry-After")))
    except (OSError, HTTPException, ValueError, RecursionError):
        pass
    raise RecordError(f"{source} could not confirm the record. Check the public identifier or try later.", status)


def lookup(ref):
    """The title, version, DOI, link and related IDs of one public record, or RecordError."""
    source, rid, url, pin = route(ref)
    indexed = None
    try:
        item = read(source, url)
    except RecordError as error:
        # A refused request is never repeated. DataCite lists the same DOI, so its public details can be checked there.
        if source != "Zenodo" or error.status != 403:
            raise
        indexed = rid
        source, rid, url, pin = route("doi:10.5281/zenodo." + indexed)
        item = read(source, url)
    need(isinstance(item, dict))

    def is_doi(value):
        return clean_doi(value).lower() == rid.lower()

    doi, link, version, related = rid, None, None, {}

    def add(value):
        if not isinstance(value, str) or len(value) > 260 or len(related) >= 30:
            return
        found = clean_doi(value)
        if found:
            related[found] = None
        elif value.lower().startswith("https://osf.io/") and osf_id(value):
            related[f"https://osf.io/{osf_id(value)}/"] = None

    if source == "Zenodo":
        meta, state = item.get("metadata"), str(item.get("status"))
        need(type(item.get("id")) in (int, str) and str(item["id"]) == rid and isinstance(meta, dict)
             and (item.get("is_published") is True or state == "published" or item.get("submitted") is True)
             and item.get("is_published") is not False and not item.get("is_deleted") and not item.get("tombstone")
             and not HIDDEN.fullmatch(state))
        title, version, link = meta.get("title"), meta.get("version"), "https://zenodo.org/records/" + rid
        doi = clean_doi(item.get("doi") or get(item, "pids", "doi", "identifier") or meta.get("doi"))
        need(not doi.lower().startswith("10.5281/zenodo.") or doi.lower() == "10.5281/zenodo." + rid)
        for entry in items(meta.get("related_identifiers")):
            add(get(entry, "identifier"))
    elif source == "Figshare":
        title, version = item.get("title"), item.get("version")
        need(type(item.get("id")) in (int, str) and str(item["id"]) == rid and item.get("is_public") is not False
             and item.get("is_active") is not False and not HIDDEN.fullmatch(str(item.get("status")))
             and (not pin or type(version) in (int, str) and str(version) == pin))
        doi = clean_doi(item.get("doi"))
        start = "10.6084/m9.figshare."
        need(not doi.lower().startswith(start) or doi.lower()[len(start):] in (rid, f"{rid}.v{version}"))
        link = url if pin and not doi.lower().endswith(".v" + pin) else None
        for entry in items(item.get("related_materials")):
            add(get(entry, "identifier"))
        for entry in (*items(item.get("references")), item.get("resource_doi")):
            add(entry)
    elif source == "Harvard Dataverse":
        data = item.get("data")
        numbers = get(data, "versionNumber"), get(data, "versionMinorNumber")
        need(item.get("status") == "OK" and get(data, "versionState") == "RELEASED" and is_doi(get(data, "datasetPersistentId"))
             and all(type(n) is int for n in numbers))
        version = "%d.%d" % numbers
        fields = {}
        for field in items(get(data, "metadataBlocks", "citation", "fields")):
            fields.setdefault(str(get(field, "typeName")), get(field, "value"))
        title = fields.get("title")
        for entry in items(fields.get("publication")):
            add(get(entry, "publicationIDNumber", "value"))
            add(get(entry, "publicationURL", "value"))
    elif source == "DataCite":
        data, a = item.get("data"), get(item, "data", "attributes")
        need(get(data, "type") == "dois" and get(a, "state") == "findable" and is_doi(get(data, "id")) and is_doi(get(a, "doi")))
        others = items(a.get("relatedIdentifiers"))
        if indexed:
            client = get(data, "relationships", "client", "data")
            need(get(client, "type") == "clients" and get(client, "id") == "cern.zenodo"
                 and a.get("url") in ("https://zenodo.org/doi/" + rid, "https://zenodo.org/records/" + indexed,
                                      "https://zenodo.org/record/" + indexed)
                 and not any(get(entry, "relationType") == "HasVersion" for entry in others))
            source, rid = "DataCite (Zenodo DOI)", indexed
        title, version = get(a, "titles", 0, "title"), a.get("version")
        for entry in others:
            add(get(entry, "relatedIdentifier"))
    else:
        message = item.get("message")
        need(item.get("status") == "ok" and is_doi(get(message, "DOI")))
        title, relations = get(message, "title", 0), message.get("relation")
        for entries in list(relations.values())[:30] if isinstance(relations, dict) else ():
            for entry in items(entries):
                add(get(entry, "id"))
    need(isinstance(title, str))
    title = re.sub(r"<[^<>]*>", " ", title[:4000])
    title = trim(re.sub(f"[{WHITE}\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]+", " ", title))[:500]
    need(title)
    found = {"source": source, "id": f"{rid}.v{pin}" if pin else rid, "title": title,
             "url": link or ("https://doi.org/" + doi if doi else url), "doi": doi, "related": list(related)}
    if type(version) in (int, str) and re.fullmatch(r"[A-Za-z0-9 ._+-]{1,48}", str(version)):
        found["version"] = str(version)
    return found


def assess(record, doi="", registration="", preprint="", title=None):
    """Whether a record is the expected one, by its identifiers."""
    if not record or not record.get("title"):
        return {"status": "missing", "note": "No public record verified."}
    expected, found = clean_doi(doi).lower(), clean_doi(record.get("doi")).lower()
    if expected and expected == found:
        return {"status": "match", "note": "Exact DOI match. This checks the identifier only."}
    studies = {osf_id(registration), osf_id(preprint)} - {None}
    for value in items(record.get("related")):
        other = clean_doi(value).lower()
        if expected and other == expected or osf_id(other or value) in studies:
            return {"status": "uncertain",
                    "note": "Related identifier listed. Check the relationship and version before linking studies."}
    if expected and found:
        return {"status": "different",
                "note": "Different DOIs. Related datasets, papers and versions often have distinct identifiers."}
    if isinstance(title, str) and trim(title).lower() == record["title"].lower():
        return {"status": "uncertain", "note": "Titles agree. A matching title alone cannot establish identity."}
    return {"status": "uncertain", "note": "No exact DOI comparison or explicit relation available. Check the cited record."}
