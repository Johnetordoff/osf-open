"""Anonymous metadata transport shared by the API Kit and both public MCP servers.

This module also ships alone. Never import a user session, config or transfer client.
The adapters remain responsible for their public visibility and field projections.
"""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import json
import math
import re
from urllib.error import HTTPError
from urllib.parse import parse_qsl
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://api.osf.io/v2/"
MAX_BYTES = 4 * 1024 * 1024
_PATH = re.compile(
    r"(?:nodes|registrations|preprints)/"
    r"(?:[a-z0-9]{5,12}(?:_v[1-9][0-9]{0,5})?/"
    r"(?:(?:contributors|files/osfstorage(?:/[a-f0-9]{24})?)/)?)?", re.ASCII | re.I)
_SECRET = re.compile(
    r"https?://|\S+@\S+\.\S+|\bbearer\s+|"
    r"(?:view[_-]?only|token|api[_-]?key|client[_-]?secret|authorization|password|signature)\s*[:=]",
    re.I,
)
_DOI = re.compile(r"(?:https://doi\.org/)?10\.17605/osf\.io/([a-z0-9]{5,12})/?", re.ASCII | re.I)


class MetadataError(Exception):
    """Only fixed messages and normalized delay seconds reach the caller."""


def _retry_hint(headers):
    # This anonymous module ships independently. Never echo a server header.
    value = (headers or {}).get("Retry-After")
    if not isinstance(value, str) or len(value) > 80 or not value.isascii():
        return None
    value = value.strip()
    try:
        if value.isdecimal():
            seconds = int(value)
        else:
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                return None
            seconds = math.ceil((when - datetime.now(timezone.utc)).total_seconds())
        return f"Retry after {max(1, seconds)} seconds."
    except (ValueError, TypeError, OverflowError):
        return None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _validate(path):
    if not isinstance(path, str) or len(path) > 4096 or "#" in path or not path.isprintable():
        raise MetadataError("Invalid public request.")
    route, _, query = path.partition("?")
    if not _PATH.fullmatch(route):
        raise MetadataError("Expected a public metadata route.")
    seen = set()
    for key, value in parse_qsl(query, strict_parsing=True, keep_blank_values=True,
                                max_num_fields=6, errors="strict"):
        if key in seen or not value.isprintable() or not value:
            raise MetadataError("Invalid public parameters.")
        seen.add(key)
        if key == "filter[title][icontains]":
            if len(value) > 200 or _SECRET.search(value):
                raise MetadataError("Use public title keywords only. Omit URLs and credentials.")
        elif key == "fields[registrations]" and re.fullmatch("[a-z_,]{1,300}", value):
            continue
        elif key == "embed" and value == "users":
            continue
        elif key in ("page", "page[size]") and re.fullmatch("[1-9][0-9]{0,3}", value):
            if int(value) > (1000 if key == "page" else 10):
                raise MetadataError("Invalid public page.")
        else:
            raise MetadataError("Invalid public parameters.")


def total_count(payload):
    """Prefer current pagination metadata and support older API versions."""
    for section in (payload, payload.get("links")):
        meta = section.get("meta") if isinstance(section, dict) else None
        n = meta.get("total") if isinstance(meta, dict) else None
        if type(n) is int and 0 <= n < 2**53:
            return n
    return None


def read_metadata(path, *, open_get=None):
    """Run a bounded GET against the official API. No user URL or auth arguments."""
    try:
        _validate(path)
        request = Request(BASE + path, method="GET", headers={
            "Accept": "application/vnd.api+json",
            "User-Agent": "OpenOSF-public/1 (+https://github.com/Johnetordoff/osf-open)",
        })
        response = (open_get(request) if open_get is not None
                    else build_opener(_NoRedirect()).open(request, timeout=10))
        with response:
            if getattr(response, "status", 200) != 200:
                raise MetadataError("Unexpected public response status.")
            body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise MetadataError("OSF response too large. Try fewer results.")
        payload = json.loads(body)
        if (not isinstance(payload, dict) or not isinstance(payload.get("data"), (dict, list))
                or payload.get("errors")):
            raise MetadataError("Unexpected OSF response.")
        return payload
    except HTTPError as exc:
        exc.close()
        if exc.code in (401, 403, 404, 410):
            raise MetadataError("Public OSF record unavailable.") from None
        if exc.code in (429, 503):
            hint = _retry_hint(exc.headers) or "Please try again later."
            prefix = "OSF rate limit reached." if exc.code == 429 else "OSF returned HTTP 503."
            raise MetadataError(f"{prefix} {hint}") from None
        raise MetadataError(f"OSF returned HTTP {exc.code}.") from None
    except (OSError, HTTPException):
        raise MetadataError("Unable to reach OSF. Please try again later.") from None
    except (ValueError, RecursionError):
        raise MetadataError("Invalid OSF response.") from None


def _project_listing(payload):
    # Older Study Ledger adapters look for the total only in links.meta.
    # Normalize this one response locally. Never follow returned links.
    total = total_count(payload)
    if total is not None:
        links = payload.get("links")
        links = links if isinstance(links, dict) else {}
        meta = links.get("meta")
        payload["links"] = {**links, "meta": {
            **(meta if isinstance(meta, dict) else {}), "total": total}}


def _normalize_links(item):
    attrs = item.get("attributes") if isinstance(item, dict) else None
    if not isinstance(attrs, dict):
        return
    for key in ("prereg_links", "data_links"):
        links = attrs.get(key)
        if not isinstance(links, list):
            continue
        for i, link in enumerate(links[:10]):
            if not isinstance(link, str):
                continue
            if key == "prereg_links" and link.startswith("10.") and _DOI.fullmatch(link):
                links[i] = "https://doi.org/" + link
            elif re.search(r"(?:[?&](?:client_secret|refresh_token|id_token)=)|#.*[=%]", link, re.I):
                # Keep the slot so the consumer still signals omission.
                links[i] = None


def connect(adapter):
    """Bind a newly loaded, process-local osf_api adapter before serving requests.

    The legacy scripts share one internal read hook. This keeps their command,
    pagination, MCP schemas, visibility filters and 429 handling unchanged.
    """
    if adapter._BASE != BASE:
        raise ValueError("Expected the public OSF adapter.")
    opener = getattr(adapter, "_open_get", None)
    if opener is None:
        def opener(request):
            return adapter._http.open(request, timeout=10)

    def read(path):
        try:
            payload = read_metadata(path, open_get=opener)
        except MetadataError as error:
            raise adapter.OSFError(str(error)) from None
        if isinstance(payload["data"], list):
            _project_listing(payload)
        else:
            _normalize_links(payload["data"])
        return payload

    adapter._read = read
