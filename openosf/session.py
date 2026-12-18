"""Bounded stdlib HTTP transport for the OpenOSF Python client."""

import base64
import gzip
import http.client
import json
import math
import random
import re
import ssl
import threading
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qsl, quote, unquote, urlencode, urljoin, urlsplit

from . import __version__
from .exceptions import (IntegrityError, PolicyError, RateLimitError,
                         TransportError, UnauthorizedException)
from .policy import decide, write_eligibility


def _check_url(url):
    if not isinstance(url, str) or re.search(r"[\x00-\x20\\\x7f]", url):
        raise PolicyError("Unsafe URL")
    try:
        value = urlsplit(url)
        _ = value.port
    except ValueError:
        raise PolicyError("Malformed URL") from None
    if (not value.hostname or value.username is not None or value.fragment
            or not value.netloc.isascii() or '%' in value.netloc
            or (value.scheme != "https" and not
                (value.scheme == "http" and value.hostname in {"localhost", "127.0.0.1", "::1"}))):
        raise PolicyError("Unsafe origin")
    return value


def _origin(url):
    parsed = _check_url(url)
    return parsed.scheme, parsed.netloc.lower()


@dataclass(frozen=True)
class Profile:
    """Explicit trust boundaries. Only loopback can use plain HTTP."""

    api: str
    files: str | None
    cas: str | None = None
    web: str | None = None
    official: bool = False
    basic: bool = False
    downloads: tuple = ()

    def __post_init__(self):
        for endpoint in (self.api, self.files, self.cas, self.web, *self.downloads):
            if endpoint:
                value = _check_url(endpoint)
                if value.query:
                    raise ValueError("Profile endpoints cannot include a query")
                host = value.hostname.rstrip(".")
                if host == "osf.io" or host.endswith(".osf.io"):
                    object.__setattr__(self, "official", True)
        if self.official and self.basic:
            raise PolicyError("Use a token or OAuth for official OSF services")


_ORACLE = "https://idvyorynw6xy.compat.objectstorage.us-ashburn-1.oraclecloud.com/"
# UAT1 origins from CenterForOpenScience/angular-osf-playwright config/environments.ts.
PROFILES = {
    "production": Profile("https://api.osf.io/v2/", "https://files.us.osf.io/",
                          "https://accounts.osf.io/", "https://osf.io/", True,
                          downloads=(_ORACLE,)),
    "test": Profile("https://api.test.osf.io/v2/", "https://files.us.test.osf.io/",
                    "https://accounts.test.osf.io/", "https://test.osf.io/", True),
    "uat1": Profile("https://api.uat1.osf.io/v2/", "https://files.us.uat1.osf.io/",
                    "https://accounts.uat1.osf.io/", "https://uat1.osf.io/", True, downloads=(_ORACLE,)),
}


def resolve_profile(value):
    if isinstance(value, Profile):
        return value
    if value not in PROFILES:
        raise PolicyError("Unknown server profile")
    return PROFILES[value]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _opener(trust_env=False):
    # Environment proxies are opt-in. No cookies or automatic redirects.
    proxy = urllib.request.ProxyHandler(None if trust_env else {})
    return urllib.request.build_opener(proxy, _NoRedirect())


def _delay(header):
    try:
        raw = str(header).strip()
        if re.fullmatch(r"[0-9]+", raw):
            seconds = float(raw)
            return seconds if math.isfinite(seconds) else None
        when = parsedate_to_datetime(raw)
        if when.tzinfo is not None:
            return max(0, math.ceil(when.timestamp() - time.time()))
    except (TypeError, ValueError, OverflowError, OSError):
        pass
    return None


class Response:
    def __init__(self, raw):
        self.status_code = raw.status
        self.headers = raw.headers
        self._body = raw
        coding = self.headers.get("Content-Encoding", "identity").lower()
        if coding not in ("gzip", "identity", ""):
            raw.close()
            raise IntegrityError("Unsupported content encoding")
        self.raw = gzip.GzipFile(fileobj=raw) if coding == "gzip" else raw

    def json(self, max_bytes=16 * 1024 * 1024):
        try:
            payload = self.raw.read(max_bytes + 1)
            if len(payload) > max_bytes:
                raise IntegrityError("Response exceeds metadata limit")
            return json.loads(payload)
        except (UnicodeError, ValueError, RecursionError):
            raise IntegrityError("Invalid JSON response") from None
        except (http.client.HTTPException, OSError, EOFError, zlib.error):
            raise TransportError("Response body interrupted") from None
        finally:
            self.close()

    def close(self):
        try:
            self.raw.close()
        finally:
            if self.raw is not self._body:
                self._body.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class OSFSession:
    """Single-principal session. Never share a mutable session between accounts."""

    _cooldowns = {}
    _lock = threading.Lock()

    def __init__(self, username=None, password=None, token=None, *, profile="production",
                 allow_write=False, scopes=(), timeout=20, opener=None, clock=None,
                 max_retries=2, max_requests=None, api_only=False, trust_env=False,
                 retry_throttled_reads=False):
        self._profile = resolve_profile(profile)
        if api_only and (token is not None or username is not None or allow_write):
            raise PolicyError("This session only supports anonymous metadata reads")
        if not 0 < timeout <= 600 or not 0 <= max_retries <= 5:
            raise ValueError("Invalid timeout or retry budget")
        self._api_only = api_only
        self._base_url = self.profile.api.rstrip("/") + "/"
        self._files = {_origin(self.profile.files)} if self.profile.files else set()
        if self.profile == PROFILES["production"]:
            self._files.add(_origin("https://files.osf.io"))
        self._opener = opener
        self._trust_env = trust_env
        self._local_cooldowns = {} if opener is not None else self._cooldowns
        self._clock = clock or (lambda: datetime.now(timezone.utc).date())
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_throttled_reads = retry_throttled_reads
        self.max_requests = max_requests
        self.request_count = 0
        self.last_request = None
        self._closed = False
        self.allow_write = allow_write
        self._scope_limit = frozenset(scopes.split() if isinstance(scopes, str) else scopes)
        self.headers = {"Accept": "application/vnd.api+json", "Accept-Charset": "utf-8",
                        "User-Agent": f"OpenOSF/{__version__}", "Accept-Encoding": "identity"}
        self.generation = 0
        self._clear_identity()
        if token is not None:
            self.token_auth(token)
        elif username is not None and password is not None:
            self.basic_auth(username, password)

    @property
    def profile(self):
        return self._profile

    @property
    def base_url(self):
        return self._base_url

    def build_url(self, *parts):
        segments = []
        for part in parts:
            for key in str(part).strip("/").split("/"):
                if key in {"", ".", ".."}:
                    raise ValueError("Invalid API path")
                segments.append(quote(key, safe=""))
        return self.base_url + "".join(key + "/" for key in segments)

    def _clear_identity(self):
        self.generation += 1
        self.auth = self.token = self.subject = None
        self.headers.pop("Authorization", None)
        self._verified_until = 0
        self.scopes = frozenset()
        self._projects = {}
        self._links = set()

    def token_auth(self, token):
        if self._api_only or not isinstance(token, str) or not re.fullmatch(r"[\x21-\x7e]+", token):
            raise UnauthorizedException("Valid token required for this profile")
        self._clear_identity()
        self.token = token
        self.headers["Authorization"] = "Bearer " + token

    def basic_auth(self, username, password):
        if self._api_only or not self.profile.basic or not username or not password:
            raise PolicyError("Basic authentication is disabled for this profile. Use OAuth or a token.")
        self._clear_identity()
        self.auth = username, password

    def logout(self):
        self._clear_identity()

    def close(self):
        self.logout()
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def authorize(self, project_id, kind, permissions):
        """Bind a freshly read node's role, never a CLI-supplied role."""
        self._projects[project_id] = (kind, frozenset(permissions or ()))
        self._links = {record for record in self._links if record[0] != project_id}

    def advertise(self, project_id, links):
        """Remember mutation links on models for this principal and node."""
        for field, operation in (("upload", "create_file"), ("new_folder", "mkdir"),
                                 ("delete", "remove_file")):
            link = links.get(field)
            if isinstance(link, str) and link:
                self._links.add((project_id, operation, link))

    def verify_grants(self):
        if not self.token or not self.profile.cas:
            raise UnauthorizedException("A token and verified CAS profile are required")
        response = self._send("GET", self.profile.cas.rstrip("/") + "/oauth2/profile",
                              audience="cas")
        with response:
            if response.status_code != 200:
                raise UnauthorizedException("Identity check failed", status=response.status_code)
            data = response.json(65536)
        if (not isinstance(data, dict) or not isinstance(data.get("id"), str) or not data["id"]
                or not isinstance(data.get("scope"), list)
                or not all(isinstance(item, str) for item in data["scope"])):
            raise UnauthorizedException("Invalid identity or scope response")
        if self.subject and self.subject != data["id"]:
            self.logout()
            raise UnauthorizedException("Account changed during the session")
        self.subject = data["id"]
        self.scopes = frozenset(data["scope"])
        if self._scope_limit:
            self.scopes &= self._scope_limit
        self._verified_until = time.monotonic() + 30
        return self.scopes

    def _today(self):
        now = self._clock()
        if isinstance(now, datetime):
            return now.astimezone(timezone.utc).date() if now.tzinfo else None
        return now if isinstance(now, date) else None

    def require_write(self, project_id, operation="create_file"):
        if self._api_only or not self.allow_write or self._closed:
            raise PolicyError("Enable writes explicitly for this session")
        kind, roles = self._projects.get(project_id, ("unknown", ()))
        fields = dict(resource=kind, permissions=roles, official=self.profile.official,
                      opt_in=True, capability=True)
        # Refuse a closed phase, immutable resource or missing role before CAS.
        write_eligibility(operation, today=self._today(), **fields).enforce(operation)
        if time.monotonic() >= self._verified_until:
            self.verify_grants()
        decide(operation, today=self._today(), actor="verified",
               scopes=self.scopes, **fields).enforce(operation)

    def _mutation(self, method, url, project_id, params):
        if method not in {"PUT", "DELETE"} or not project_id or _origin(url) not in self._files:
            raise PolicyError("Only advertised file-service mutations are supported")
        path = unquote(_check_url(url).path)
        prefix = "/v1/resources/" + str(project_id) + "/providers/"
        if (not path.startswith(prefix) or not path[len(prefix):].split("/")[0]
                or "\\" in path or {"..", "."}.intersection(path.split("/"))):
            raise PolicyError("Mutation target does not match the selected project")
        query = parse_qsl(urlsplit(url).query, keep_blank_values=True)
        existing = dict(query)
        params = params or {}
        if (len(existing) != len(query) or {"name", "conflict"}.intersection(existing)
                or set(params) - {"name", "kind"} or set(params).intersection(existing)):
            raise PolicyError("Unexpected file operation parameters")
        kind = params.get("kind", existing.get("kind"))
        if "name" in params:
            name = params["name"]
            if (not isinstance(name, str) or name in ("", ".", "..")
                    or re.search(r"[/\\\x00-\x1f\x7f]", name)):
                raise PolicyError("Invalid destination name")
        if method == "DELETE":
            operation = "remove_file"
            if path.endswith("/") or params or kind not in (None, "file"):
                raise PolicyError("Folder deletion is disabled")
        elif kind == "folder":
            operation = "mkdir"
        elif kind in (None, "file"):
            operation = "create_file"
        else:
            raise PolicyError("Unknown file service operation")
        if (project_id, operation, url) not in self._links:
            raise PolicyError("Missing advertised mutation link for this identity")
        return operation

    def get(self, url, **kwargs):
        return self._send("GET", url, **kwargs)

    def put(self, url, **kwargs):
        return self._send("PUT", url, **kwargs)

    def delete(self, url, **kwargs):
        return self._send("DELETE", url, **kwargs)

    def post(self, url, **kwargs):
        raise PolicyError("Raw POST is unavailable for OSF project content")

    def patch(self, url, **kwargs):
        raise PolicyError("Raw PATCH is unavailable for OSF project content")


    def _dispatch(self, request):
        origin = _origin(request.full_url)
        with self._lock:
            wait = self._local_cooldowns.get(origin, 0) - time.monotonic()
            if wait > 0:
                raise RateLimitError("Server cooldown in effect", status=429, retry_after=math.ceil(wait))
            if self.max_requests is not None and self.request_count >= self.max_requests:
                raise PolicyError("Session request budget exhausted")
            self.request_count += 1
            self.last_request = time.time()
        if self._opener is None:
            self._opener = _opener(self._trust_env)
        try:
            return self._opener.open(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            return exc

    def _send(self, method, url, *, project_id=None, params=None, data=None,
              headers=None, stream=False, audience=None):
        if self._closed:
            raise PolicyError("Session closed")
        origin = _origin(url)
        if audience == "cas":
            if method != "GET" or not self.profile.cas or url != self.profile.cas.rstrip("/") + "/oauth2/profile":
                raise PolicyError("Invalid identity endpoint")
        elif (not self._api_only and stream and method == "GET" and self.profile.web
              and origin == _origin(self.profile.web)
              and re.fullmatch(r"/(?:download/[a-zA-Z0-9]+|[a-zA-Z0-9]+/download)/?", urlsplit(url).path)):
            pass
        elif not url.startswith(self.base_url) and (self._api_only or origin not in self._files):
            raise PolicyError("URL outside the selected service profile")
        if method == "GET" and data is not None:
            raise PolicyError("Request body is not allowed on GET")
        if method != "GET":
            operation = self._mutation(method, url, project_id, params)
        if params:
            url += ("&" if "?" in url else "?") + urlencode(params, doseq=True)
        allowed = {"accept", "accept-charset", "accept-encoding", "user-agent", "content-type",
                   "content-length", "if-match", "if-none-match", "if-range", "range",
                   "if-modified-since", "cache-control", "x-api-version"}
        if headers and set(k.lower() for k in headers) - allowed:
            raise PolicyError("Unsupported request header")
        outgoing = {key: val for key, val in self.headers.items() if key.lower() in allowed}
        outgoing.update(headers or {})
        if self.token and not self._api_only and (origin in self._files or audience == "cas"
                                                   or url.startswith(self.base_url)):
            outgoing["Authorization"] = "Bearer " + self.token
        elif self.auth and not self._api_only and url.startswith(self.base_url):
            value = base64.b64encode(":".join(self.auth).encode()).decode()
            outgoing["Authorization"] = "Basic " + value
        if data is not None:
            outgoing.setdefault("Content-Type", "application/octet-stream")
        if method != "GET":
            self.require_write(project_id, operation)
        attempts = 0
        redirects = 0
        throttled = False
        while True:
            request = urllib.request.Request(url, data=data, headers=outgoing, method=method)
            try:
                raw = self._dispatch(request)
            except (OSError, http.client.HTTPException, ValueError) as exc:
                cause = getattr(exc, "reason", exc)
                if (method != "GET" or attempts >= self.max_retries or
                        isinstance(cause, (ssl.SSLError, ValueError))):
                    raise TransportError(
                        "Read request failed" if method == "GET" else
                        "Write result unknown. Reconcile before retrying.", operation=method) from None
                raw = None
            if raw is not None:
                status = raw.status
                if status in (301, 302, 303, 307, 308):
                    raw.close()
                    location = raw.headers.get("Location")
                    if (method != "GET" or not location or audience or self._api_only
                            or redirects >= 4):
                        raise PolicyError("Redirect refused", status=status)
                    destination = urljoin(url, location)
                    other = _origin(destination)
                    known = {_origin(host) for host in self.profile.downloads}
                    here = _origin(url)
                    if here in known or (other in known and here not in self._files):
                        raise PolicyError("Untrusted object-store redirect chain")
                    if other != _origin(url):
                        if not stream or other not in known | self._files:
                            raise PolicyError("Untrusted redirect origin")
                        outgoing = {k: v for k, v in outgoing.items() if
                                    k.lower() in {"range", "if-range", "accept-encoding", "user-agent"}}
                    if other == _origin(self.base_url) and not destination.startswith(self.base_url):
                        raise PolicyError("Redirect outside API")
                    redirects += 1
                    url = destination
                    continue
                if status in (401, 403):
                    self._verified_until = 0
                    self._projects.clear()
                    self._links.clear()
                    if status == 401:
                        raw.close()
                        raise UnauthorizedException("Credential rejected", status=401, operation=method)
                delay = _delay(raw.headers.get("Retry-After"))
                if status == 429:
                    raw.close()
                    delay = max(1, delay) if delay is not None else 2
                    with self._lock:
                        key = _origin(url)
                        self._local_cooldowns[key] = max(self._local_cooldowns.get(key, 0),
                                                         time.monotonic() + delay)
                    # Only replay a safe read, at most once across the whole redirect
                    # chain. _dispatch rechecks shared deadlines and request limits.
                    if (method == "GET" and not audience and self.retry_throttled_reads
                            and not throttled and attempts < self.max_retries and delay <= 4
                            and (self.max_requests is None or self.request_count < self.max_requests)):
                        throttled = True
                        attempts += 1
                        time.sleep(delay + random.uniform(0.05, 0.15))
                        continue
                    raise RateLimitError("Rate limited. Defer further requests.", status=429,
                                         operation=method, retry_after=delay)
                if (method != "GET" or status not in {408, 500, 502, 503, 504}
                        or attempts >= self.max_retries or (delay and delay > 4)):
                    return Response(raw)
                raw.close()
            wait = random.uniform(0.1, 0.25) * 2 ** attempts
            if raw is not None and delay:
                wait = max(wait, delay)
            time.sleep(wait)
            attempts += 1

