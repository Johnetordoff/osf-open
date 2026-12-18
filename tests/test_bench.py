"""Exercise the real client and benchmark using synthetic transport responses."""
from io import BytesIO
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import Request

import osf_api as api
import osf_bench as bench


def fixture(request, timeout):
    base = api._BASE + "nodes/" + bench.PROJECT + "/"
    if request.full_url == base:
        return BytesIO(json.dumps({"data": {"type": "nodes", "id": bench.PROJECT,
                                            "attributes": {"public": True, "title": "Sample"}}}).encode())
    if request.full_url.startswith((base + "contributors/?", base + "files/osfstorage/?")):
        return BytesIO(b'{"data":[]}')
    raise AssertionError("Unexpected route")


class BenchTests(unittest.TestCase):
    def test_equal_outputs_alternating_order_and_measured_bytes(self):
        opener = Mock(side_effect=fixture)
        receipt = bench.benchmark(2, bench.Meter(opener, interval=0))
        self.assertNotIn("stopped", receipt)
        self.assertNotIn("Sample", str(receipt))
        self.assertEqual(opener.call_count, 16)
        self.assertEqual([row["first"] for row in receipt["pairs"]], ["separate", "bundled"])
        parent_bytes = len(fixture(opener.call_args_list[0].args[0], timeout=10).read())
        for arm, count in [("separate", 5), ("bundled", 3)]:
            self.assertEqual(receipt[arm]["gets"], count)
            expected = (count - 2) * parent_bytes + 2 * len(b'{"data":[]}')
            self.assertEqual(receipt[arm]["body_bytes"], expected)

    def test_unequal_outputs_stop_without_publishing_medians(self):
        opener = Mock(side_effect=fixture)
        with patch.object(api, "study", return_value={"record": "changed"}):
            receipt = bench.benchmark(2, bench.Meter(opener, interval=0))
        self.assertIn("stopped", receipt)
        self.assertNotIn("bundled", receipt)
        self.assertFalse(receipt["pairs"][0]["equal"])
        self.assertEqual(opener.call_count, 5)

    def test_throttle_stops_before_next_request_and_restores_transport(self):
        original = api._http.open
        opener = Mock(side_effect=HTTPError("url", 429, "secret", {}, BytesIO()))
        receipt = bench.benchmark(2, bench.Meter(opener, interval=0))
        self.assertEqual(receipt["failed_arm"], "separate")
        self.assertNotIn("secret", str(receipt))
        opener.assert_called_once()
        self.assertEqual(api._http.open, original)

    def test_bounded_public_gets_only(self):
        opener = Mock()
        meter = bench.Meter(opener)
        for count in (0, 5, True, 1.0):
            with self.assertRaises(ValueError):
                bench.benchmark(count, meter)
        url = api._BASE + "nodes/" + bench.PROJECT + "/"
        for req in [Request(url, method="POST"), Request(url, headers={"Authorization": "secret"}),
                    Request("https://example.invalid/")]:
            with self.assertRaises(api.OSFError):
                meter.open(req, timeout=10)
        opener.assert_not_called()

    def test_lookup_replays_only_the_fixed_destination_and_counts_all_reads(self):
        guid = api._BASE + "guids/ywsdm/"
        node = api._BASE + "nodes/ywsdm/"

        def replay(request, timeout):
            if request.full_url == guid:
                raise HTTPError(guid, 302, "moved", {"Location": node}, BytesIO())
            return fixture(request, timeout)

        opener = Mock(side_effect=replay)
        result = bench.benchmark(1, bench.Meter(opener, 0), lookup=True)
        self.assertNotIn("stopped", result)
        self.assertEqual([c.args[0].full_url for c in opener.call_args_list], [guid, node, node, node])
        self.assertEqual(result["pairs"][0]["resolve_first"]["guid_redirects"], 1)

    def test_lookup_refuses_unexpected_location(self):
        for url in ["https://other.invalid/", api._BASE + "nodes/ywsdm/?key=secret"]:
            opener = Mock(side_effect=HTTPError("url", 302, "moved", {"Location": url}, BytesIO()))
            result = bench.benchmark(1, bench.Meter(opener, 0), lookup=True)
            self.assertIn("stopped", result)
            self.assertNotIn("secret", str(result))
            opener.assert_called_once()
