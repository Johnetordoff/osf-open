"""Confidential OSF OAuth client. Keep one flow per server-side browser session.

Supply a random, authenticated browser session identifier. The client secret
and bearer tokens stay in memory. Never log callbacks or profile responses.
"""
import http.client
import re
import secrets
import threading
import time
from urllib.parse import parse_qsl, urlencode
from urllib.request import Request

from .exceptions import PolicyError, TransportError, UnauthorizedException
from .session import Response, _check_url


class OAuthFlow:
    def __init__(self, session, client_id, client_secret, redirect_uri):
        if (not session.profile.cas or session._api_only or not client_id or not client_secret
                or _check_url(redirect_uri).query or "?" in redirect_uri):
            raise PolicyError("A configured CAS host, confidential app and exact redirect URI are required")
        self._session = session
        self._client_id = client_id
        self._secret = client_secret
        self._redirect = redirect_uri
        self._base = session.profile.cas.rstrip("/") + "/oauth2/"
        self._pending = None
        self._refresh_token = None
        self._expires = 0
        self._generation = None
        self._lock = threading.RLock()

    def authorization_url(self, browser_id, scopes=("osf.full_read",), offline=False):
        if (not browser_id or not isinstance(browser_id, str) or not scopes
                or isinstance(scopes, str)
                or any(not re.fullmatch(r"osf\.[a-z0-9._]+", s) for s in scopes)):
            raise ValueError("Provide a browser session ID and a sequence of OSF scopes")
        with self._lock:
            if self._session._closed:
                raise PolicyError("Session closed")
            state = secrets.token_urlsafe(32)
            self._pending = (browser_id, state, time.monotonic() + 300, self._session.generation,
                             frozenset(scopes), bool(offline))
            return self._base + "authorize?" + urlencode({
                "response_type": "code", "state": state, "client_id": self._client_id,
                "redirect_uri": self._redirect, "scope": " ".join(scopes),
                "access_type": "offline" if offline else "online",
            })

    def _post(self, endpoint, fields):
        if self._session._closed:
            raise PolicyError("Session closed")
        request = Request(self._base + endpoint, data=urlencode(fields).encode("ascii"),
                          headers={"Accept": "application/json",
                                   "Content-Type": "application/x-www-form-urlencoded"})
        try:
            raw = self._session._dispatch(request)
        except (OSError, ValueError, http.client.HTTPException):
            raise TransportError("CAS response unavailable", operation=endpoint) from None
        with Response(raw) as response:
            if endpoint == "revoke" and response.status_code == 204:
                return
            if response.status_code != 200 or endpoint != "token":
                raise UnauthorizedException("CAS denied OAuth request", status=response.status_code)
            return response.json(65536)

    def _install(self, fields, *, expected=None, offline=True, subject=None):
        session = self._session
        try:
            payload = self._post("token", {**fields, "client_id": self._client_id,
                                           "client_secret": self._secret})
            if (not isinstance(payload, dict) or str(payload.get("token_type")).lower() != "bearer"
                    or not isinstance(payload.get("access_token"), str)
                    or type(payload.get("expires_in")) is not int or payload["expires_in"] <= 0):
                raise UnauthorizedException("Invalid OAuth token response")
            session.token_auth(payload["access_token"])
            grants = session.verify_grants()
            if subject and session.subject != subject:
                raise UnauthorizedException("OAuth account changed")
            if expected is not None and not expected.issubset(grants):
                raise UnauthorizedException("Requested OAuth scopes were not granted")
            refresh = payload.get("refresh_token", self._refresh_token if subject else None)
            self._refresh_token = refresh if offline and isinstance(refresh, str) else None
            self._expires = time.monotonic() + payload["expires_in"]
            self._generation = session.generation
            return session.subject
        except Exception:
            self.logout()
            raise

    def complete(self, browser_id, callback_url):
        with self._lock:
            pending, self._pending = self._pending, None
            if not pending:
                raise UnauthorizedException("Unknown or already consumed authorization")
            browser, state, until, generation, scopes, offline = pending
            path, _, query = callback_url.partition("?")
            try:
                pairs = parse_qsl(query, strict_parsing=True, max_num_fields=10, keep_blank_values=True)
            except ValueError:
                raise UnauthorizedException("Malformed OAuth callback") from None
            values = dict(pairs)
            if (generation != self._session.generation or path != self._redirect or "#" in query
                    or len(values) != len(pairs) or time.monotonic() >= until or browser_id != browser
                    or "error" in values or not values.get("code")
                    or not secrets.compare_digest(state.encode(), values.get("state", "").encode())):
                raise UnauthorizedException("OAuth callback rejected or login cancelled")
            return self._install({"grant_type": "authorization_code", "code": values["code"],
                                  "redirect_uri": self._redirect}, expected=scopes, offline=offline)

    def refresh(self):
        """Renew an expiring offline grant once, or return the current subject."""
        with self._lock:
            if self._generation != self._session.generation:
                raise UnauthorizedException("Sign in again")
            if time.monotonic() < self._expires - 30:
                return self._session.subject
            if not self._refresh_token:
                self.logout()
                raise UnauthorizedException("No refresh token. Sign in again.")
            return self._install({"grant_type": "refresh_token", "refresh_token": self._refresh_token},
                                 subject=self._session.subject, expected=self._session.scopes)

    def logout(self, revoke=False):
        with self._lock:
            session = self._session
            token = self._refresh_token or session.token
            try:
                if revoke and token and self._generation == session.generation:
                    self._post("revoke", {"token": token})
            finally:
                self._pending = self._generation = self._refresh_token = None
                self._expires = 0
                session.logout()

