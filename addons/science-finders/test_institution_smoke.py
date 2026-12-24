"""Ported from institution-smoke.test.mjs. No network."""
import asyncio
import json
from pathlib import Path
import sys
import unittest
import urllib.parse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finder  # noqa: E402
from institution_smoke import FIXTURES, parse_gate, probe  # noqa: E402

NOW = 1797746400000  # 2026-12-20T06:00:00Z
HOSTS = {"smithsonian": "smithsonian.figshare.com", "crick": "crick.figshare.com", "janelia": "janelia.figshare.com",
         "usda": "agdatacommons.nal.usda.gov"}


def gate(key, phase="exact", deadline="2026-12-20T05:59:00Z"):
    return parse_gate([key, phase, "--not-before", deadline], NOW)


class InstitutionSmoke(unittest.TestCase):
    def test_missing_or_invalid_gate_cannot_run(self):
        for args in ([], ["crick", "exact"], ["crick", "exact", "--not-before", "not a date"],
                     ["all", "exact", "--not-before", "2026-12-20T05:59:00Z"]):
            with self.assertRaises(ValueError):
                parse_gate(args, NOW)

    def test_future_shared_cooldown_prevents_requests(self):
        calls, log = [], []

        def fetcher(*_):
            calls.append(1)
            raise RuntimeError("unexpected")
        ok = asyncio.run(probe(gate("crick", "exact", "2026-12-20T07:00:00Z"), fetcher=fetcher, now=lambda: NOW, log=log.append))
        self.assertFalse(ok)
        self.assertEqual(calls, [])
        self.assertEqual(log[0]["status"], "SKIPPED_COOLDOWN")

    def test_each_phase_checks_identity_within_one_call(self):
        for key, f in FIXTURES.items():
            for phase in ("exact", "search"):
                with self.subTest(key=key, phase=phase):
                    calls, log = [], []
                    row = {"id": f["id"], "type": "dois", "attributes": {
                        "doi": f["id"], "state": "findable", "url": "https://" + HOSTS[key] + "/example",
                        "titles": [{"title": "Fixture " + f["titleWords"][0]}]}}

                    def fetcher(url, deadline, method="GET", body=None, headers=None):
                        calls.append(url)
                        u = urllib.parse.urlsplit(url)
                        self.assertEqual(u.scheme + "://" + u.netloc, "https://api.datacite.org")
                        self.assertEqual(method, "GET")
                        return finder.Response(200, {}, [json.dumps({"data": row if phase == "exact" else [row]}).encode()])
                    self.assertTrue(asyncio.run(probe(gate(key, phase), fetcher=fetcher, now=lambda: NOW, log=log.append)))
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(log[-1]["status"], "PASS_EXACT_API" if phase == "exact" else "PASS_SEARCH_API")

    def test_429_records_cooldown_and_never_retries(self):
        calls, log = [], []

        def fetcher(*_):
            calls.append(1)
            return finder.Response(429, {"retry-after": "7200"})
        self.assertFalse(asyncio.run(probe(gate("crick"), fetcher=fetcher, now=lambda: NOW, log=log.append)))
        self.assertEqual(len(calls), 1)
        self.assertEqual(next(x for x in log if x.get("status") == "COOLDOWN")["nextEligibleUTC"], "2026-12-20T08:00:00.000Z")
        self.assertEqual(log[-1]["status"], "THROTTLED")


if __name__ == "__main__":
    unittest.main()
