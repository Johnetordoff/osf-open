"""Offline regression checks for the exact institution-probe contracts."""
from datetime import datetime, timezone
from email.message import Message
from io import BytesIO
import json
import subprocess
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import institution_qa as qa


class InstitutionQATests(unittest.TestCase):
    def test_uva_version_and_identity(self):
        source = {"provider": "uva-libradata", "id": "doi:" + qa.UVA_DOI,
                  "source": "https://doi.org/" + qa.UVA_DOI, "version": "1.0", "title": "Fixture"}
        for bad in ({"id": "doi:10.18130/V3/OTHER"}, {"version": "2.0"}, {"title": " "},
                    {"source": "https://example.invalid/"}):
            with patch.object(qa.institutions, "uva_search", return_value=[{**source, **bad}]) as read:
                self.assertEqual(qa.outcome("uva")["reason"], "content")
                read.assert_called_once_with(qa.UVA_DOI, size=1)
        with patch.object(qa.institutions, "uva_search", return_value=[source]):
            self.assertEqual(qa.outcome("uva")["reason"], "pass")

    def test_vcu_is_identify_only(self):
        fixture = {"provider": "vcu-scholars-compass", "base_url": qa.institutions.VCU, "name": "VCU fixture"}
        with patch.object(qa.institutions, "vcu_identify", return_value=fixture) as identify:
            self.assertEqual(qa.outcome("vcu")["reason"], "pass")
            identify.assert_called_once_with()
        with patch.object(qa.institutions, "vcu_identify", return_value={**fixture, "base_url":"https://example.invalid"}):
            self.assertEqual(qa.outcome("vcu")["reason"], "content")

    def test_invenio_exact_public_record(self):
        for name, (provider, identifier, doi) in qa.RECORDS.items():
            origin = qa.invenio_read.base(provider).replace("/api/records", "/records")
            fixture = {"provider": provider, "id": identifier, "doi": doi,
                       "title": "Fixture", "source": origin + "/" + identifier}
            for bad in ({"id": "wrong"}, {"doi": "10.1234/other"}, {"source": origin + "/other"}):
                with patch.object(qa.invenio_read, "fetch", return_value={**fixture, **bad}) as read:
                    self.assertEqual(qa.outcome(name)["reason"], "content")
                    read.assert_called_once_with(provider, identifier)
            with patch.object(qa.invenio_read, "fetch", return_value=fixture):
                self.assertEqual(qa.outcome(name)["reason"], "pass")

    def test_throttle_one_attempt_with_sanitized_deadline(self):
        headers = Message()
        headers["Retry-After"] = "7200"
        def denied():
            try:
                raise HTTPError("https://example.invalid/private?secret=x", 429, "private", headers, None)
            except HTTPError:
                raise qa.AdapterError("Private upstream detail") from None
        clock = lambda: datetime(2026, 12, 20, 2, tzinfo=timezone.utc)
        with patch.object(qa.institutions, "vcu_identify", side_effect=denied) as request:
            result = qa.outcome("vcu", clock=clock)
            request.assert_called_once_with()
        self.assertEqual(result["http_status"], 429)
        self.assertEqual(result["reason"], "http")
        self.assertEqual(result["retry_not_before"], "2026-12-20T04:00:00+00:00")
        self.assertNotIn("private", json.dumps(result).lower())
        self.assertEqual(qa.retry_not_before("Sun, 20 Dec 2026 05:00:00 GMT", clock()), "2026-12-20T05:00:00+00:00")
        self.assertIsNone(qa.retry_not_before("private", clock()))

    def test_sandbox_throttle_without_deadline_stops_until_a_separate_check(self):
        name = "zenodo-sandbox"
        provider, identifier, doi = qa.RECORDS[name]
        endpoint = qa.invenio_read.base(provider) + "/" + identifier
        clock = lambda: datetime(2026, 12, 20, 3, 55, tzinfo=timezone.utc)
        later = lambda: datetime(2026, 12, 20, 4, 25, tzinfo=timezone.utc)
        good = {"id": int(identifier), "doi": doi, "metadata": {"title": "Synthetic example"}}
        with patch.object(qa.invenio_read, "build_opener") as create:
            get = create.return_value.open
            get.side_effect = [HTTPError(endpoint, 429, "private", Message(), None),
                               BytesIO(json.dumps(good).encode())]
            first = qa.outcome(name, clock)
            self.assertEqual(first, {"integration": "provider-invenio-sandbox", "phase": "adapter",
                                     "reason": "http", "http_status": 429, "checked_at": clock().isoformat()})
            self.assertEqual(get.call_count, 1)
            recovered = qa.outcome(name, later)
            self.assertEqual((recovered["http_status"], recovered["reason"]), (200, "pass"))
            self.assertEqual(get.call_count, 2)
            for args, _ in get.call_args_list:
                self.assertEqual((args[0].get_method(), args[0].full_url), ("GET", endpoint))
                self.assertFalse(args[0].has_header("Authorization"))

    def test_isolated_timeout_or_invalid_reply_never_retried(self):
        for failure in (subprocess.TimeoutExpired("fake", 22), OSError("private")):
            with patch.object(qa.subprocess, "run", side_effect=failure) as run:
                self.assertNotEqual(qa.isolated("uva")["reason"], "pass")
                run.assert_called_once()
        with patch.object(qa.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b'{"reason":"pass"}', b"secret")) as run:
            self.assertEqual(qa.isolated("uva")["reason"], "unverified")
            run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
