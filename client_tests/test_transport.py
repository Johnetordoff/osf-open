"""Offline server, credential and mutation gates. No credentials or network."""
import gzip
import io
import json
import ssl
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from email.utils import format_datetime
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from openosf.exceptions import (IntegrityError, PolicyError, RateLimitError, TransportError,
                                UnauthorizedException)
from openosf.oauth import OAuthFlow
from openosf.session import OSFSession, Profile, PROFILES

PROFILE = Profile("https://api.example.org/v2/", "https://files.example.org/",
                  "https://identity.example.org/", "https://example.org/", basic=True)
TOKEN = "test-secret-only"
GRANT = {"id": "actor", "scope": ["osf.full_write"]}
URL = "https://files.us.uat1.osf.io/v1/resources/abc12/providers/osfstorage/data"
OPEN = date(2027, 2, 18)
CLOSED = date(2027, 2, 19)


class Reply(io.BytesIO):
    def __init__(self, status=200, headers=None, body=b""):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode())
        self.status = status
        self.headers = headers or {}


class Opener:
    def __init__(self, *responses):
        self.queue = list(responses)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        response = self.queue.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    @property
    def mutations(self):
        return [req for req in self.requests if req.get_method() != "GET"]


def writable(opener, *, roles=("read", "write"), kind="nodes", clock=lambda: OPEN, **opts):
    session = OSFSession(token=TOKEN, profile="uat1", allow_write=True, opener=opener,
                         clock=clock, **opts)
    session.authorize("abc12", kind, roles)
    session.advertise("abc12", {"upload": URL, "delete": URL})
    return session


class TransportTests(unittest.TestCase):
    def test_P01_P06_basic_auth_is_opt_in(self):
        with self.assertRaises(PolicyError):
            OSFSession("n", "p")
        op = Opener(Reply(), Reply())
        s = OSFSession("n", "p", profile=PROFILE, opener=op)
        self.assertEqual(s.auth, ("n", "p"))
        self.assertNotIn("Authorization", s.headers)
        self.assertEqual(s.build_url("/nodes/", "/abc12/"), PROFILE.api + "nodes/abc12/")
        s.get(s.build_url("nodes")).close()
        s.token_auth(TOKEN)
        self.assertIsNone(s.auth)
        s.get(s.build_url()).close()
        self.assertTrue(op.requests[0].get_header("Authorization").startswith("Basic "))
        self.assertEqual(op.requests[1].get_header("Authorization"), f"Bearer {TOKEN}")
        s.basic_auth("other", "pw")
        self.assertIsNone(s.token)
        self.assertNotIn("Authorization", s.headers)

    def test_O01_O08_O09_anonymous_budget_and_profile(self):
        op = Opener(Reply(), Reply(302, {"Location": PROFILE.api}))
        s = OSFSession(profile=PROFILE, api_only=True, max_requests=2, opener=op)
        s.get(s.base_url).close()
        self.assertNotIn("Authorization", op.requests[0].headers)
        for attempt in (lambda: s.token_auth(TOKEN), lambda: s.get(PROFILE.files),
                        lambda: s.get(s.base_url, headers={"Authorization": TOKEN}),
                        lambda: s.get(s.base_url), lambda: s.get(s.base_url)):
            with self.assertRaises((PolicyError, UnauthorizedException)):
                attempt()
        self.assertEqual(s.request_count, 2)

    def test_O09_untrusted_origins_and_redirects(self):
        op = Opener(Reply(302, {"Location": "https://elsewhere.invalid/path?signature=secret"}))
        s = OSFSession(token=TOKEN, opener=op)
        for url in ("http://api.osf.io/v2/", "https://bad@api.osf.io/v2/",
                    "https://api.osf.io.evil.invalid/v2/", "https://api.test.osf.io/v2/",
                    "https://api.osf.io/v2/\n", s.base_url):
            with self.assertRaises(PolicyError) as err:
                s.get(url, stream=True)
            self.assertNotIn("secret", str(err.exception))
        self.assertEqual(len(op.requests), 1)

    def test_S02_S04_terminal_object_store(self):
        for name in ("production", "uat1"):
            profile = PROFILES[name]
            signed = profile.downloads[0] + "a?signature=fixture"
            op = Opener(Reply(302, {"Location": profile.files + "v1/resources/test"}),
                        Reply(302, {"Location": signed}), Reply(body=b"fake"))
            s = OSFSession(token=TOKEN, profile=name, opener=op)
            with s.get(profile.web + "download/abc12/", stream=True) as response:
                self.assertEqual(response.raw.read(), b"fake")
            self.assertEqual([r.get_header("Authorization") for r in op.requests], [None]*3)
            op.queue.extend([Reply(302, {"Location": signed}),
                             Reply(302, {"Location": signed})])
            with self.assertRaises(PolicyError):
                s.get(profile.files + "v1/resources/test", stream=True)
            self.assertEqual(op.requests[-2].get_header("Authorization"), "Bearer " + TOKEN)
            self.assertIsNone(op.requests[-1].get_header("Authorization"))
            with self.assertRaises(PolicyError):
                s.get(signed, stream=True)

    def test_F01_retry_after(self):
        when = format_datetime(datetime(2099, 1, 1, tzinfo=timezone.utc), usegmt=True)
        for header in ("3600", when, "invalid", None):
            raw = Reply(429, {"Retry-After": header})
            op = Opener(raw)
            s = OSFSession(opener=op)
            for _ in range(2):
                with self.assertRaises(RateLimitError) as err:
                    s.get(s.base_url)
                self.assertGreater(err.exception.retry_after, 0)
                self.assertEqual(err.exception.status, 429)
            self.assertEqual(s.request_count, 1)
            self.assertTrue(raw.closed)

    def test_F01_bounded_throttle_recovery(self):
        for status in (200, 429):
            op = Opener(Reply(429, {"Retry-After": "2"}), Reply(status))
            s = OSFSession(opener=op, retry_throttled_reads=True)
            now = [100.]
            def advance(seconds):
                self.assertGreaterEqual(seconds, 2)
                now[0] += seconds
            with patch("openosf.session.time.monotonic", side_effect=lambda: now[0]), \
                    patch("openosf.session.time.sleep", side_effect=advance) as sleep:
                if status == 200:
                    s.get(s.base_url).close()
                else:
                    with self.assertRaises(RateLimitError):
                        s.get(s.base_url)
                self.assertEqual(sleep.call_count, 1)
                self.assertEqual(s.request_count, 2)
                self.assertEqual(op.requests[0].full_url, op.requests[1].full_url)

    @patch("openosf.session.time.sleep")
    def test_F01_never_replay_writes_or_exceed_rate_budget(self, sleep):
        op = Opener(Reply(body=GRANT), Reply(429, {"Retry-After": "2"}))
        s = writable(op, retry_throttled_reads=True)
        with self.assertRaises(RateLimitError):
            s.put(URL, project_id="abc12", data=b"payload")
        self.assertEqual(len(op.mutations), 1)
        for budget, delay in ((1, "1"), (10, "300")):
            s = OSFSession(opener=Opener(Reply(429, {"Retry-After": delay})),
                           retry_throttled_reads=True, max_requests=budget)
            with self.assertRaises(RateLimitError):
                s.get(s.base_url)
            self.assertEqual(s.request_count, 1)
        sleep.assert_not_called()

    @patch("openosf.session.time.sleep")
    def test_F02_retries_and_tls(self, sleep):
        for status in (408, 500, 502, 503, 504):
            op = Opener(Reply(status), TimeoutError(), Reply(body={"ok": True}))
            s = OSFSession(opener=op)
            self.assertEqual(s.get(s.base_url).json(), {"ok": True})
            self.assertEqual(s.request_count, 3)
        self.assertEqual(sleep.call_count, 10)
        op = Opener(ssl.SSLError(TOKEN))
        s = OSFSession(opener=op)
        with self.assertRaises(TransportError) as err:
            s.get(s.base_url)
        self.assertNotIn(TOKEN, str(err.exception))
        self.assertEqual(s.request_count, 1)

    def test_F03_F10_gzip_and_invalid_json(self):
        op = Opener(Reply(body=b"<html>login</html>"),
                    Reply(headers={"Content-Encoding": "gzip"}, body=gzip.compress(b'{"x":5}')),
                    Reply(body=b'{"too":"long"}'))
        s = OSFSession(opener=op)
        with self.assertRaises(IntegrityError):
            s.get(s.base_url).json()
        self.assertEqual(s.get(s.base_url).json(), {"x": 5})
        with self.assertRaises(IntegrityError):
            s.get(s.base_url).json(max_bytes=4)

    def test_T02_O03_W12_grant_role_then_single_attempt(self):
        op = Opener(Reply(body=GRANT), TimeoutError(TOKEN))
        s = writable(op)
        with self.assertRaises(TransportError):
            s.put(URL, project_id="abc12", data=b"payload")
        self.assertEqual(len(op.mutations), 1)
        self.assertEqual(op.requests[0].full_url, "https://accounts.uat1.osf.io/oauth2/profile")
        self.assertEqual(op.requests[-1].data, b"payload")

    def test_O07_invalid_write_permissions(self):
        for grant in ({"id": "user", "scope": ["osf.full_read"]},
                      {"id": "user", "scope": ["osf.users.profile_read"]},
                      {"id": "user", "scope": "osf.full_write"}, {"scope": ["osf.full_write"]}):
            op = Opener(Reply(body=grant))
            s = writable(op, scopes=["osf.full_write"])
            with self.assertRaises((PolicyError, UnauthorizedException)):
                s.delete(URL, project_id="abc12")
            self.assertFalse(op.mutations)

    def test_T03_T05_cutover_rechecked_at_dispatch(self):
        now = OPEN
        op = Opener(Reply(body=GRANT), Reply(201))
        s = writable(op, clock=lambda: now)
        s.require_write("abc12")
        self.assertEqual(s.put(URL, project_id="abc12", data=b"").status_code, 201)
        now = CLOSED
        for verb in (s.put, s.delete, s.post, s.patch):
            with self.assertRaises(PolicyError):
                verb(URL, project_id="abc12")
        self.assertEqual(len(op.mutations), 1)

    def test_T08_O08_no_unverified_targets(self):
        op = Opener()
        for opts in ({"roles": ["read"]}, {"kind": "registrations"},
                     {"clock": lambda: None}, {"clock": lambda: datetime(2027, 2, 18)}):
            with self.assertRaises(PolicyError):
                writable(op, **opts).put(URL, project_id="abc12")
        s = writable(op)
        for link in (URL + "other", URL.replace("abc12", "other"), s.base_url):
            with self.assertRaises(PolicyError):
                s.put(link, project_id="abc12")
        s.token_auth("replacement")
        with self.assertRaises(PolicyError):
            s.put(URL, project_id="abc12")
        self.assertFalse(op.requests)

    def test_P08_401_and_409(self):
        op = Opener(Reply(body=GRANT), Reply(409), Reply(401))
        s = writable(op)
        with s.put(URL, project_id="abc12") as response:
            self.assertEqual(response.status_code, 409)
        with self.assertRaises(UnauthorizedException) as err:
            s.get(URL, stream=True)
        self.assertEqual(err.exception.status, 401)


class OAuthTests(unittest.TestCase):
    callback = "https://app.example.org/auth/osf/callback"
    browser = "synthetic-session"
    token = {"access_token": TOKEN, "token_type": "Bearer", "expires_in": 3600}

    def setUp(self):
        self.op = Opener()
        self.s = OSFSession(profile=PROFILE, opener=self.op)
        self.flow = OAuthFlow(self.s, "client", "synthetic-secret", self.callback)

    def begin(self, offline=False):
        url = self.flow.authorization_url(self.browser, ("osf.full_write",), offline)
        self.assertNotIn("secret", url)
        self.assertTrue(url.startswith(PROFILE.cas + "oauth2/authorize?"))
        state = parse_qs(urlsplit(url).query)["state"][0]
        return self.callback + "?state=" + state + "&code=synthetic-code"

    def test_O04_O05_exchange_callback_replay(self):
        self.op.queue.extend([Reply(body=self.token), Reply(body=GRANT)])
        cb = self.begin()
        self.assertEqual(self.flow.complete(self.browser, cb), "actor")
        self.assertEqual(self.s.subject, "actor")
        self.assertEqual(self.op.requests[0].full_url, PROFILE.cas + "oauth2/token")
        with self.assertRaises(UnauthorizedException):
            self.flow.complete(self.browser, cb)
        self.assertEqual(len(self.op.requests), 2)
        self.flow.logout()
        self.assertIsNone(self.s.token)

    def test_O05_cancel_wrong_state_wrong_browser_duplicate_code_and_late(self):
        for change in (lambda x: x.replace("state=", "state=x"), lambda x: x + "&code=second",
                       lambda x: x.replace("app.", "test."), lambda x: x + "&error=access_denied"):
            with self.assertRaises(UnauthorizedException):
                self.flow.complete(self.browser, change(self.begin()))
        with self.assertRaises(UnauthorizedException):
            self.flow.complete("another", self.begin())
        late = self.begin()
        self.flow.logout()
        with self.assertRaises(UnauthorizedException):
            self.flow.complete(self.browser, late)
        self.assertEqual(self.op.requests, [])

    def test_O06_missing_refresh(self):
        self.op.queue.extend([Reply(body=self.token | {"expires_in": 1}), Reply(body=GRANT)])
        self.flow.complete(self.browser, self.begin())
        with self.assertRaises(UnauthorizedException):
            self.flow.refresh()
        self.assertIsNone(self.s.token)

    def test_O06_refresh_singleflight_and_revoke(self):
        self.op.queue.extend([Reply(body=self.token | {"expires_in": 1, "refresh_token": "refresh"}),
                              Reply(body=GRANT), Reply(body=self.token), Reply(body=GRANT), Reply(204)])
        self.flow.complete(self.browser, self.begin(True))
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(lambda i: self.flow.refresh(), range(8))), ["actor"] * 8)
        self.assertEqual(sum(b"grant_type=refresh_token" in (r.data or b"")
                             for r in self.op.requests), 1)
        self.flow.logout(revoke=True)
        self.assertEqual(self.op.requests[-1].full_url, PROFILE.cas + "oauth2/revoke")
        self.assertIsNone(self.s.token)

    def test_O07_insufficient_grants(self):
        self.op.queue.extend([Reply(body=self.token),
                              Reply(body=GRANT | {"scope": ["osf.full_read"]})])
        with self.assertRaises(UnauthorizedException):
            self.flow.complete(self.browser, self.begin())
        self.assertIsNone(self.s.token)

