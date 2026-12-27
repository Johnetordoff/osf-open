"""Small, unauthenticated read-only client for https://developer.osf.io/."""

from datetime import date
from email.utils import parsedate_to_datetime
import json
import math
import re
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

_BASE = "https://api.osf.io/v2/"
_ENDPOINTS = {"project": "nodes", "registration": "registrations", "preprint": "preprints"}
_REGISTRATION_DOI = r"10\.17605/osf\.io/([a-z0-9]{5,12})/?"
_MAX_BYTES = 4 * 1024 * 1024
_MAX_RETRY_SECONDS = 2
# Also enforced by the standalone public transport, which ships separately.
_PRIVATE_QUERY = re.compile(
    r"https?://|\S+@\S+\.\S+|\bbearer\s+|"
    r"(?:view[_-]?only|token|api[_-]?key|client[_-]?secret|authorization|password|signature)\s*[:=]",
    re.I,
)
_PRIVATE_LINK_FIELDS = {
    "view_only", "viewonly", "key", "token", "access_token", "api_key", "apikey",
    "refresh_token", "id_token", "client_secret", "password", "authorization",
    "sig", "signature", "x_amz_signature", "x_goog_signature", "x_amz_security_token",
}
_RECORD_PATHS = {
    "project": r"([a-z0-9]+)(?:/overview)?",
    "registration": r"(?:(?:registrations|registries/[a-z0-9_-]+)/)?([a-z0-9]+)(?:/overview)?",
    "preprint": r"(?:preprints/[a-z0-9_-]+/)?([a-z0-9_]+)",
}


class OSFError(Exception):
    """An input or service failure safe to display to a caller."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_http = build_opener(_NoRedirect())


def _retry_seconds(value):
    """Accept a bounded delta or a standard HTTP date. Ignore unknown signals."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if re.fullmatch(r"[0-9]{1,9}", value):
        return max(1, int(value))
    if re.fullmatch(r"[A-Za-z]{3}, \d{2} [A-Za-z]{3} \d{4} \d{2}:\d{2}:\d{2} GMT", value):
        try:
            return max(1, math.ceil(parsedate_to_datetime(value).timestamp() - time.time()))
        except (ValueError, OverflowError, OSError):
            pass
    return None


def _open_get(req):
    """Retry a rate-limited public GET at most once within its original timeout."""
    timeout = 10
    deadline = time.monotonic() + timeout
    for attempt in range(2):
        try:
            return _http.open(req, timeout=timeout)
        except HTTPError as exc:
            if exc.code != 429:
                raise
            exc.close()
            delay = _retry_seconds((exc.headers or {}).get("Retry-After"))
            if (attempt or delay is None or delay > _MAX_RETRY_SECONDS
                    or delay >= deadline - time.monotonic()):
                when = f"in {delay} seconds" if delay else "later"
                raise OSFError(f"OSF rate limit reached. Please try again {when}.") from None
            time.sleep(delay)
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise OSFError("OSF rate limit reached. Please try again later.") from None


def _read(path):
    req = Request(_BASE + path, headers={
        "Accept": "application/vnd.api+json",
        "User-Agent": "osf-open/0.3.2 (+https://github.com/Johnetordoff/osf-open)",
    })
    try:
        with _open_get(req) as response:
            body = response.read(_MAX_BYTES + 1)
        if len(body) > _MAX_BYTES:
            raise OSFError("OSF response too large. Try fewer results.")
        payload = json.loads(body)
        if not isinstance(payload, dict) or "data" not in payload:
            raise OSFError("Unexpected OSF response.")
        return payload
    except HTTPError as exc:
        exc.close()
        if exc.code in (401, 403, 404, 410):
            raise OSFError("Public OSF record unavailable.") from None
        raise OSFError(f"OSF returned HTTP {exc.code}.") from None
    except (OSError, HTTPException):
        raise OSFError("Unable to reach OSF. Please try again later.") from None
    except (ValueError, RecursionError):
        raise OSFError("Invalid OSF response.") from None


def _endpoint(kind):
    if not isinstance(kind, str) or kind not in _ENDPOINTS:
        raise OSFError("Choose project, registration or preprint.")
    return _ENDPOINTS[kind]


def _valid_id(kind, value):
    suffix = r"(?:_v[1-9][0-9]{0,5})?" if kind == "preprint" else ""
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9]{5,12}" + suffix, value, re.ASCII | re.I)


def _identifier(kind, value):
    """Extract a GUID from a public OSF reference. Never request a supplied URL."""
    if isinstance(value, str) and len(value) <= 512:
        flags = re.ASCII | re.I
        # These collections also match the bare record ID syntax.
        if re.fullmatch(r"https://osf\.io/(?:preprints|registries|registrations)/?", value, flags):
            raise OSFError("Use a record URL or the lookup returned by osf_search.")
        match = re.fullmatch(r"https://osf\.io/" + _RECORD_PATHS[kind] + "/?", value, flags)
        if not match:
            match = re.fullmatch(re.escape(_BASE) + _ENDPOINTS[kind] + r"/([a-z0-9_]+)/?", value, flags)
        if not match and kind == "registration":
            match = re.fullmatch(r"(?:https://doi\.org/)?" + _REGISTRATION_DOI, value, flags)
        if match:
            value = match[1]
        if _valid_id(kind, value):
            return value.lower()
    raise OSFError("Use a public OSF ID, matching OSF record or API link, or OSF registration DOI. "
                   "Omit credentials, queries and fragments.")


def _link(value):
    """Only return well-formed, credential-free HTTPS links. Never follow them."""
    if not isinstance(value, str) or len(value) > 1024 or re.search(r"[\s\\\x00-\x1f]", value):
        return False
    try:
        parts = urlsplit(value)
        if parts.fragment and ("=" in parts.fragment or "%" in parts.fragment):
            return False
        if any(k.lower().replace("-", "_") in _PRIVATE_LINK_FIELDS
               for k, _ in parse_qsl(parts.query, keep_blank_values=True)):
            return False
        return (parts.scheme == "https" and parts.hostname and parts.username is None
                and parts.port in (None, 443))
    except ValueError:
        return False


def _prereg_link(value):
    """Match the public client's OSF DOI normalization without following the link."""
    if isinstance(value, str) and re.fullmatch(_REGISTRATION_DOI, value, re.ASCII | re.I):
        return "https://doi.org/" + value
    return value


def _record(item, kind, *, detail):
    if not isinstance(item, dict) or item.get("type") != _ENDPOINTS[kind]:
        raise OSFError("Unexpected OSF record type.")
    guid = item.get("id")
    attrs = item.get("attributes")
    if not _valid_id(kind, guid) or not isinstance(attrs, dict):
        raise OSFError("Malformed OSF record.")
    if attrs.get("public") is not True or attrs.get("embargoed"):
        raise OSFError("Public OSF record unavailable.")
    links = item.get("links") if isinstance(item.get("links"), dict) else {}
    url = f"https://osf.io/{guid}/"
    html = links.get("html")
    if _link(html) and html.startswith("https://osf.io/"):
        try:
            if _identifier(kind, html) == guid.lower():
                url = html
        except OSFError:
            pass  # Retain the canonical URL for this exact record and version.
    result = {
        "id": guid, "kind": kind, "url": url,
        "api_url": f"{_BASE}{_ENDPOINTS[kind]}/{guid}/",
        "withdrawn": bool(attrs.get("withdrawn") or attrs.get("date_withdrawn")),
    }
    if not detail:
        result["lookup"] = {"kind": kind, "identifier": guid}
    truncated = False
    for field, size in (("title", 512), ("description", 4000 if detail else 400),
                        ("date_registered", 64), ("date_published", 64), ("date_modified", 64),
                        ("doi", 256), ("article_doi", 256), ("registration_supplement", 256)):
        value = attrs.get(field)
        if isinstance(value, str):
            result[field] = value[:size]
            truncated |= len(value) > size
    if _link(links.get("preprint_doi")):
        result["preprint_doi"] = links["preprint_doi"]
    if detail and not result["withdrawn"]:
        for key in ("data_links", "prereg_links"):
            values = attrs.get(key)
            if isinstance(values, list):
                candidates = values[:10]
                if key == "prereg_links":
                    candidates = [_prereg_link(v) for v in candidates]
                result[key] = [v for v in candidates if _link(v)]
                truncated |= len(result[key]) < len(values)
        answers = attrs.get("registration_responses")
        if isinstance(answers, dict):
            # Preserve OSF keys verbatim. Some schemas use opaque field IDs.
            result["registration_responses"] = selected = {}
            remaining = 16000
            for key, value in answers.items():
                if len(selected) >= 100 or remaining <= 0:
                    truncated = True
                    break
                # File attachments and nested metadata are out of scope.
                if isinstance(value, list) and all(isinstance(x, str) for x in value):
                    value = "\n".join(value)
                if not isinstance(value, str) or len(key) > 128:
                    truncated = True
                    continue
                excerpt = value[:min(remaining, 2000)]
                selected[key] = excerpt
                remaining -= len(key) + len(excerpt)
                truncated |= len(excerpt) < len(value)
    result["truncated"] = truncated
    return result


def _page_params(limit, page):
    if type(limit) is not int or not 1 <= limit <= 10:
        raise OSFError("Limit must be an integer from 1 to 10.")
    if type(page) is not int or not 1 <= page <= 1000:
        raise OSFError("Page must be an integer from 1 to 1000.")
    params = {"page[size]": limit}
    if page != 1:
        params["page"] = page
    return params


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _nested(row, *keys):
    for key in keys:
        row = _mapping(row).get(key)
    return row


def _plain(value):
    return isinstance(value, str) and not re.search(r"[\x00-\x1f\x7f-\x9f]", value)


def _count(value):
    return value if type(value) is int and 0 <= value < 2**53 else None


def _list(payload, page, limit, convert):
    """Use OSF pagination metadata as a hint, never follow its next-page URL."""
    data = payload["data"]
    if not isinstance(data, list):
        raise OSFError("Expected a list of OSF records.")
    links = _mapping(payload.get("links"))
    total = _count(_nested(payload, "meta", "total"))
    if total is None:
        total = _count(_nested(links, "meta", "total"))
    results = []
    for row in data[:limit]:
        item = convert(_mapping(row))
        if item is not None:
            results.append(item)
    return {
        "results": results, "omitted": min(len(data), limit) - len(results), "page": page,
        "next_page": page + 1 if page < 1000 and links.get("next") else None,
        "total": total,
    }


def search(kind, query, limit=5, page=1):
    """Search public titles by case-insensitive substring, returning one page."""
    endpoint = _endpoint(kind)
    if not isinstance(query, str):
        raise OSFError("Provide a title query.")
    query = query.strip()
    if not 1 <= len(query) <= 200 or not query.isprintable():
        raise OSFError("Enter 1 to 200 printable characters.")
    if _PRIVATE_QUERY.search(query):
        raise OSFError("Use public title keywords only. Omit URLs, email addresses and credentials.")
    params = urlencode({"filter[title][icontains]": query, **_page_params(limit, page)})

    payload = _read(f"{endpoint}/?{params}")
    seen = set()
    malformed = False

    def summary(row):
        nonlocal malformed
        # Withdrawn records may have only a tombstone with no public flag.
        attrs = _mapping(row.get("attributes"))
        if attrs.get("public") is not True or attrs.get("embargoed"):
            return None
        if row.get("type") != endpoint or not _valid_id(kind, row.get("id")):
            malformed = True
            return None
        key = row["id"].lower()
        if key in seen:
            return None
        seen.add(key)
        # Check the full bounded response for the same typed ID and version.
        # A later tombstone or conflicting citation must suppress the hit too.
        hit = _record(row, kind, detail=False)
        for other in payload["data"]:
            if (other is row or not isinstance(other, dict) or other.get("type") != endpoint
                    or not _valid_id(kind, other.get("id")) or other["id"].lower() != key):
                continue
            attrs = _mapping(other.get("attributes"))
            if attrs.get("public") is not True or attrs.get("embargoed"):
                malformed = True
                return None
            copy = _record(other, kind, detail=False)
            fields = ("withdrawn", "title", "doi", "article_doi", "preprint_doi", "date_published", "date_registered")
            if any(hit.get(field) != copy.get(field) for field in fields):
                malformed = True
                return None
        return hit

    result = _list(payload, page, limit, summary)
    if malformed and not result["results"]:
        raise OSFError("Malformed OSF search results.")
    return result


def fetch(kind, identifier):
    """Read public fields for an OSF ID or URL, optionally a versioned preprint."""
    endpoint = _endpoint(kind)
    guid = _identifier(kind, identifier)
    item = _read(f"{endpoint}/{guid}/")["data"]
    record = _record(item, kind, detail=True)
    # OSF resolves an unversioned preprint ID to a specific version.
    actual = record["id"].lower()
    if actual != guid and not (kind == "preprint" and actual.split("_")[0] == guid):
        raise OSFError("OSF returned a different record.")
    return record


def _related(kind, identifier, relation, params, page, limit, convert):
    # Resolve unversioned preprints and verify the public parent before listing.
    parent = fetch(kind, identifier)
    if parent["withdrawn"]:
        raise OSFError("Listings are unavailable for withdrawn records.")
    path = f"{_endpoint(kind)}/{parent['id']}/{relation}/?{urlencode(params)}"
    return {
        "id": parent["id"], "kind": kind, "url": parent["url"], "api_url": _BASE + path,
        **_list(_read(path), page, limit, lambda row: convert(row, parent["id"])),
    }


def _file(row, parent_id):
    file_id = row.get("id")
    attrs = _mapping(row.get("attributes"))
    name, kind = attrs.get("name"), attrs.get("kind")
    if (row.get("type") != "files" or not isinstance(file_id, str)
            or not re.fullmatch(r"[0-9a-f]{24}", file_id) or kind not in ("file", "folder")
            or attrs.get("provider") != "osfstorage" or not _plain(name) or not name or len(name) > 512):
        return None
    links = _mapping(row.get("links"))
    url = links.get("html")
    html = f"https://osf.io/{parent_id}/files/osfstorage/{file_id}"
    if url not in (html, html + "/"):
        url = f"{_BASE}files/{file_id}/"
    size, modified = attrs.get("size"), attrs.get("date_modified")
    result = {
        "id": file_id, "name": name, "kind": kind, "url": url,
        "size": _count(size),
        "modified": modified[:64] if _plain(modified) else None,
    }
    download = links.get("download")
    if kind == "file" and download == f"https://osf.io/download/{file_id}/":
        result["download_url"] = download
    return result


def files(kind, identifier, limit=10, page=1, folder_id=None):
    """List public OSF Storage file and folder metadata without downloading files."""
    params = _page_params(limit, page)
    relation = "files/osfstorage"
    if folder_id is not None:
        if not isinstance(folder_id, str) or not re.fullmatch(r"[0-9a-f]{24}", folder_id):
            raise OSFError("Use a folder ID returned by osf_files.")
        relation += "/" + folder_id
    return _related(kind, identifier, relation, params, page, limit, _file)


def _contributor(row, _parent_id):
    attrs = row.get("attributes")
    if row.get("type") != "contributors" or not isinstance(attrs, dict):
        return None
    person = _mapping(_nested(row, "embeds", "users", "data"))
    name = _nested(person, "attributes", "full_name") or attrs.get("unregistered_contributor")
    embedded = person.get("id")
    related = _nested(row, "relationships", "users", "data", "id")
    if (embedded is not None and related is not None
            and (not _valid_id("user", embedded) or not _valid_id("user", related)
                 or embedded.lower() != related.lower())):
        return None  # Never assign credit to a conflicting profile.
    guid = embedded if embedded is not None else related
    if (not _plain(name) or not name.strip() or len(name) > 512
            or (guid is not None and not _valid_id("user", guid))):
        return None
    return {
        "id": guid, "name": name, "bibliographic": attrs.get("bibliographic") is True,
        "url": f"https://osf.io/{guid}/" if guid else None,
    }


def contributors(kind, identifier, limit=10, page=1):
    """List public names and citation credit, excluding unrelated profile details."""
    params = {"embed": "users", **_page_params(limit, page)}
    return _related(kind, identifier, "contributors", params, page, limit, _contributor)


def _calendar_day(value):
    """Compare just the calendar portion published by OSF, without inferring a zone."""
    if isinstance(value, str) and re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(T|$)", value):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            pass
    return None


def compare_records(plan, paper):
    """A link and date audit of two already-validated public record snapshots."""
    def cite(record):
        keys = ("id", "kind", "title", "url", "api_url", "doi", "preprint_doi",
                "article_doi", "date_registered", "date_published", "truncated", "withdrawn")
        return {k: record[k] for k in keys if k in record}

    withdrawn = plan["withdrawn"] or paper["withdrawn"]
    matched = None
    for link in paper.get("prereg_links", []) if not withdrawn else ():
        try:
            if _identifier("registration", link) == plan["id"].lower():
                matched = link
                break
        except OSFError:
            continue  # Never follow an outside link, even if a title or ID matches.
    start = _calendar_day(plan.get("date_registered"))
    end = _calendar_day(paper.get("date_published"))
    gaps = []
    if withdrawn:
        gaps.append("Withdrawn record. Do not draw study conclusions.")
    elif not matched:
        gaps.append("No matching public preregistration link found. Confirm study identity; date order is not interpretable as a registration/publication chronology.")
    if plan["truncated"] or paper["truncated"]:
        gaps.append("Some source fields were omitted or shortened.")
    if not start or not end:
        gaps.append("Registration or publication date unavailable.")
    answers = {} if withdrawn else plan.get("registration_responses", {})
    fields = [key for key, value in answers.items() if value.strip()]
    if not fields:
        gaps.append("No readable registration answers available.")
    if not paper.get("description", "").strip() or withdrawn:
        gaps.append("No usable preprint summary available.")
    days = (end - start).days if start and end and matched and not withdrawn else None
    chronology_status = ("withdrawn" if withdrawn else
                         "unconfirmed_study_identity" if not matched else
                         "dates_unavailable" if days is None else
                         "registration_before_publication" if days > 0 else
                         "registration_after_publication" if days < 0 else "same_calendar_day")
    if days is not None and days < 0:
        gaps.append("The preprint posting date precedes registration; do not infer prospective preregistration.")
    if days == 0:
        gaps.append("Same calendar day does not establish temporal ordering.")
    return {
        "registration": cite(plan), "preprint": cite(paper),
        "link_status": "withdrawn" if withdrawn else "explicit" if matched else "unconfirmed",
        "matching_prereg_link": matched,
        "chronology_status": chronology_status,
        "publication_minus_registration_days": days,
        "registration_fields": fields, "evidence_gaps": gaps,
        "scope": "Calendar posting dates and explicit links only. A date gap is shown only for an explicit matching registration link. "
                 "Even registration before publication does not establish preregistration before data collection or adherence; check the full methods and outcomes.",
    }


def compare(registration, preprint):
    """Validate both identifiers before either lookup."""
    registration = _identifier("registration", registration)
    preprint = _identifier("preprint", preprint)
    return compare_records(fetch("registration", registration), fetch("preprint", preprint))

