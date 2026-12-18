"""Small, unauthenticated read-only client for https://developer.osf.io/."""

import json
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

_BASE = "https://api.osf.io/v2/"
_ENDPOINTS = {"project": "nodes", "registration": "registrations", "preprint": "preprints"}
_MAX_BYTES = 4 * 1024 * 1024


class OSFError(Exception):
    """An input or service failure safe to display to a caller."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_http = build_opener(_NoRedirect())


def _read(path):
    req = Request(_BASE + path, headers={
        "Accept": "application/vnd.api+json",
        "User-Agent": "osf-open/0.1 (+https://github.com/Johnetordoff/osf-open)",
    })
    try:
        with _http.open(req, timeout=10) as response:
            body = response.read(_MAX_BYTES + 1)
        if len(body) > _MAX_BYTES:
            raise OSFError("OSF response too large. Try fewer results.")
        payload = json.loads(body)
        if not isinstance(payload, dict) or "data" not in payload:
            raise OSFError("Unexpected OSF response.")
        return payload["data"]
    except HTTPError as exc:
        exc.close()
        if exc.code in (401, 403, 404, 410):
            raise OSFError("Public OSF record unavailable.") from None
        if exc.code == 429:
            raise OSFError("OSF rate limit reached. Please try again later.") from None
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
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9]{5,12}" + suffix, value)


def _link(value):
    """Only return well-formed, credential-free HTTPS links. Never follow them."""
    if not isinstance(value, str) or len(value) > 1024 or re.search(r"[\s\\\x00-\x1f]", value):
        return False
    try:
        parts = urlsplit(value)
        return (parts.scheme == "https" and parts.hostname and parts.username is None
                and parts.port in (None, 443))
    except ValueError:
        return False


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
    url = links.get("html")
    if not _link(url) or urlsplit(url).netloc != "osf.io":
        url = f"https://osf.io/{guid}/"
    result = {
        "id": guid, "kind": kind, "url": url,
        "api_url": f"{_BASE}{_ENDPOINTS[kind]}/{guid}/",
        "withdrawn": bool(attrs.get("withdrawn") or attrs.get("date_withdrawn")),
    }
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
                result[key] = [v for v in values[:10] if _link(v)]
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


def search(kind, query, limit=5):
    """Search public titles by case-insensitive substring, returning one page."""
    endpoint = _endpoint(kind)
    if not isinstance(query, str):
        raise OSFError("Provide a title query.")
    query = query.strip()
    if not 1 <= len(query) <= 200 or not query.isprintable():
        raise OSFError("Enter 1 to 200 printable characters.")
    if type(limit) is not int or not 1 <= limit <= 10:
        raise OSFError("Limit must be an integer from 1 to 10.")
    params = urlencode({"filter[title][icontains]": query, "page[size]": limit})
    data = _read(f"{endpoint}/?{params}")
    if not isinstance(data, list):
        raise OSFError("Expected a list of OSF records.")
    # Withdrawn records may have only a tombstone, with no public flag.
    # A withheld result must not hide the rest of a valid search page.
    results = []
    omitted = 0
    for row in data[:limit]:
        attrs = row.get("attributes") if isinstance(row, dict) else None
        if isinstance(attrs, dict) and (attrs.get("public") is not True or attrs.get("embargoed")):
            omitted += 1
            continue
        results.append(_record(row, kind, detail=False))
    return {"results": results, "omitted": omitted}


def fetch(kind, identifier):
    """Read selected public fields for an OSF GUID, optionally a versioned preprint."""
    endpoint = _endpoint(kind)
    if not _valid_id(kind, identifier):
        raise OSFError("Use an OSF ID like abc12 or a preprint version like abc12_v2.")
    guid = identifier.lower()
    item = _read(f"{endpoint}/{guid}/")
    record = _record(item, kind, detail=True)
    # OSF resolves an unversioned preprint ID to a specific version.
    actual = record["id"].lower()
    if actual != guid and not (kind == "preprint" and actual.split("_")[0] == guid):
        raise OSFError("OSF returned a different record.")
    return record
