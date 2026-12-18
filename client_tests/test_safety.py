"""Offline checks for administrative boundaries and process-wide cooldowns."""
from datetime import date
from io import BytesIO
import unittest
from unittest.mock import patch

from openosf.exceptions import PolicyError, RateLimitError
from openosf.policy import decide
from openosf.session import OSFSession


class SafetyTests(unittest.TestCase):
    def setUp(self):
        # Exercise the normal session-sharing path, replacing only the I/O boundary.
        self.enterContext(patch.object(OSFSession, "_cooldowns", {}))
        self.opener = self.enterContext(patch("openosf.session._opener")).return_value

    def test_T07_admin_exceptions_do_not_grant_file_writes(self):
        context = dict(today=date(2027, 2, 20), actor="verified", permissions=["admin"],
                       scopes=["osf.full_write"], opt_in=True, capability=True)
        self.assertTrue(decide("fetch", **context).allowed)
        for operation in ("delete_project", "private_to_public", "public_to_private",
                          "create_view_only_link", "delete_view_only_link", "remove_file",
                          "update_file", "create_file", "mkdir"):
            with self.subTest(operation=operation):
                self.assertFalse(decide(operation, **context).allowed)
        self.opener.open.assert_not_called()

    def test_T07_raw_admin_and_file_mutations_stay_local(self):
        session = self.enterContext(OSFSession(profile="uat1", token="synthetic-admin",
                                              allow_write=True, clock=lambda: date(2027, 2, 20)))
        session.authorize("abc12", "nodes", ["read", "write", "admin"])
        node = session.build_url("nodes", "abc12")
        links = node + "view_only_links/"
        file = session.profile.files + "v1/resources/abc12/providers/osfstorage/item"
        session.advertise("abc12", {"delete": file, "upload": file})
        for verb, url, body in (
            ("delete", node, None), ("post", links, b"{}"), ("delete", links + "x/", None),
            ("patch", node, b'{"data":{"attributes":{"public":true}}}'),
            ("patch", node, b'{"data":{"attributes":{"public":false}}}'),
            ("put", file, b"changed"), ("delete", file, None),
        ):
            with self.subTest(verb=verb, url=url, body=body):
                with self.assertRaises(PolicyError):
                    getattr(session, verb)(url, project_id="abc12", data=body)
        self.assertEqual(session.request_count, 0)
        self.opener.open.assert_not_called()

    @patch("openosf.session.time.monotonic")
    def test_F01_shared_origin_cooldown_and_expiry(self, now):
        first, second, other = [self.enterContext(OSFSession(profile=p, max_retries=0))
                                for p in ("uat1", "uat1", "test")]
        responses = [BytesIO() for _ in range(3)]
        for raw, status in zip(responses, (429, 200, 200)):
            raw.status = status
            raw.headers = {"Retry-After": "30"} if status == 429 else {}
        self.opener.open.side_effect = responses
        now.return_value = 100
        with self.assertRaises(RateLimitError):
            first.get(first.build_url("nodes"))
        now.return_value = 119
        with self.assertRaises(RateLimitError) as limited:
            second.get(second.build_url("guids"))
        self.assertEqual(limited.exception.retry_after, 11)
        self.assertEqual(second.request_count, 0)
        with other.get(other.build_url("nodes")) as result:
            self.assertEqual(result.status_code, 200)
        now.return_value = 130
        with second.get(second.build_url("guids")) as result:
            self.assertEqual(result.status_code, 200)
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertTrue(all(raw.closed for raw in responses))
