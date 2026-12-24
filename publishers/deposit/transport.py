"""One allow-listed HTTPS origin, bounded replies, no redirects and no automatic retries.

A write that may have reached the provider raises Uncertain. The caller must read the provider's
state before any further write.
"""
import json
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_REPLY = 4 * 1024 * 1024
CHUNK = 1024 * 1024
TIMEOUT = 60
AGENT = "OSF-Open-Publisher/0.2"
ORIGIN = re.compile(r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


class DepositError(Exception):
    """A message key and safe parameters. Never carries a token, reply body or metadata."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key, self.params = key, params


class Rejected(DepositError):
    """The provider answered and refused, or nothing was sent. The step did not happen."""


class Unavailable(DepositError):
    """A read failed. Nothing changed at the provider."""


class Uncertain(DepositError):
    """A write may have happened. Reconcile before any other write."""


class Secret:
    """Keeps a token out of repr, logs and tracebacks."""

    def __init__(self, value):
        if (not isinstance(value, str) or not 8 <= len(value) <= 4096
                or not value.isascii() or any(c.isspace() or not c.isprintable() for c in value)):
            raise Rejected("token_invalid")
        self._value = value

    def __repr__(self):
        return "<secret>"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("Secrets are not serializable")

    def reveal(self):
        return self._value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_origin(origin):
    if not isinstance(origin, str) or not ORIGIN.fullmatch(origin):
        raise Rejected("origin_invalid")
    return origin


class Transport:
    """auth maps a token to one header, which goes only to `origin`. Hosts under `upload_domain` get no token."""

    def __init__(self, origin, token, auth, upload_domain=None, opener=None):
        self.origin, self.token, self.auth = check_origin(origin), token, auth
        self.upload_domain = upload_domain
        self.opener = opener or build_opener(NoRedirect())

    def __repr__(self):
        return f"Transport({self.origin})"

    def _allowed(self, url):
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if (parts.fragment or not ORIGIN.fullmatch(origin) or re.search(r"[\s\\\x00-\x1f\x7f]", url)
                or "/../" in parts.path + "/"):
            return False
        return origin == self.origin or bool(
            self.upload_domain and parts.netloc.endswith("." + self.upload_domain))

    def send(self, method, target, body=None, kind=None, length=None, accept="application/json", ok=(200, 201, 202, 204, 205)):
        """Return (status, headers, decoded JSON or None). body is bytes, an iterable with length, or a JSON value."""
        url = target if target.startswith("https://") else self.origin + target
        if not self._allowed(url):
            raise Rejected("url_refused")
        writing = method != "GET"
        headers = {"Accept": accept, "User-Agent": AGENT}
        if url.startswith(self.origin + "/"):
            name, value = self.auth(self.token.reveal())
            headers[name] = value
        if body is not None and not isinstance(body, (bytes, bytearray)) and length is None:
            body, kind = json.dumps(body, ensure_ascii=False).encode(), kind or "application/json"
        if body is not None:
            headers["Content-Type"] = kind or "application/octet-stream"
            headers["Content-Length"] = str(len(body) if length is None else length)
        elif writing:
            body = b""
        failed = Uncertain if writing else Unavailable
        try:
            with self.opener.open(Request(url, data=body, method=method, headers=headers), timeout=TIMEOUT) as reply:
                raw, status, got = reply.read(MAX_REPLY + 1), reply.status, reply.headers
        except HTTPError as error:
            # Never read or show the body. It can repeat private metadata.
            status = error.code
            after = error.headers.get("Retry-After", "") if error.headers else ""
            error.close()
            if status == 429:
                raise (Rejected if writing else Unavailable)(
                    "rate_limited", seconds=after if after.isdigit() else "3600") from None
            if status in (401, 403):
                raise Rejected("not_authorized", status=status) from None
            if 300 <= status < 500 and status != 408:
                raise (Rejected if writing else Unavailable)("provider_refused", status=status) from None
            raise failed("provider_failed", status=status) from None
        except (URLError, HTTPException, TimeoutError, OSError):
            raise failed("connection_failed") from None
        if len(raw) > MAX_REPLY:
            raise failed("reply_too_large")
        if status not in ok:
            raise failed("unexpected_status", status=status)
        if not raw.strip():
            return status, got, None
        try:
            return status, got, json.loads(raw)
        except (ValueError, UnicodeError, RecursionError):
            raise failed("reply_invalid") from None

    def get(self, target, **kwargs):
        return self.send("GET", target, **kwargs)[2]
