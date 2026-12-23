import unittest
from http.client import IncompleteRead
from unittest.mock import patch
import zenodo
from urllib.parse import urlsplit, parse_qs
from zenodo import search, fetch, normalize, AdapterError

RECORD = {"id": 1234, "metadata": {"title": "Example", "doi": "10.5281/zenodo.1234",
    "creators": [{"name": "Example, Alice"}]}}
class Tests(unittest.TestCase):
    def test_fetch(self):
        def fixture(url):
            self.assertEqual(url, "https://zenodo.org/api/records/1234")
            return RECORD
        self.assertEqual(fetch("1234", fixture)["doi"], "10.5281/zenodo.1234")
    def test_encoded_search(self):
        def fixture(url):
            p = urlsplit(url)
            self.assertEqual(p.netloc, "zenodo.org")
            self.assertEqual(parse_qs(p.query), {"q": ["a & b"], "page": ["2"], "size": ["5"]})
            return {"hits": {"total": {"value": 1}, "hits": [RECORD]}}
        self.assertEqual(search("a & b", 2, 5, fixture)["records"][0]["id"], "1234")
    def test_empty(self):
        self.assertEqual(search("x", transport=lambda _: {"hits": {"total": 0, "hits": []}})["records"], [])
    def test_injection(self):
        for bad in ["../deposit", "https://example.org", "1?x=1", "a", ""]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fetch(bad, lambda _: self.fail("network invoked"))
    def test_size(self):
        for bad in [0, 26, True, "2"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                search("x", size=bad, transport=lambda _: self.fail("network invoked"))
    def test_invalid(self):
        with self.assertRaises(AdapterError):
            search("x", transport=lambda _: {})
        with self.assertRaises(AdapterError):
            normalize({"id": 1})
    def test_mismatch(self):
        with self.assertRaises(AdapterError):
            fetch("999", lambda _: RECORD)
    def test_provenance(self):
        self.assertEqual(normalize(RECORD)["source"], "https://zenodo.org/records/1234")
    def test_rate_limit_propagates(self):
        def blocked(_):
            raise AdapterError("Zenodo HTTP 429")
        with self.assertRaisesRegex(AdapterError, "429"):
            search("x", transport=blocked)

    def test_search_preserves_requested_bound(self):
        def results(records):
            return search("test", size=1, transport=lambda _: {"hits": {"hits": records}})
        with self.assertRaises(AdapterError):
            results([RECORD, RECORD])
        self.assertEqual(results([RECORD])["records"][0]["id"], "1234")

    def test_missing_title_or_conflicting_dois_fail_then_recover(self):
        for changed in ({"metadata": {"title": "  "}}, {"metadata": {"title": 1}},
                        {"doi": "10.5281/zenodo.1111"}):
            with self.subTest(changed=changed), self.assertRaises(AdapterError):
                fetch("1234", lambda _: {**RECORD, **changed})
        row = fetch("1234", lambda _: {**RECORD, "doi": RECORD["metadata"]["doi"].upper()})
        self.assertEqual((row["title"], row["doi"]), ("Example", "10.5281/zenodo.1234"))

    def test_dropped_response_is_a_connection_error(self):
        with patch("zenodo.build_opener") as opener:
            reply = opener.return_value.open.return_value.__enter__.return_value
            reply.status = 200
            reply.read.side_effect = IncompleteRead(b"")
            with self.assertRaisesRegex(AdapterError, "connection unavailable"):
                zenodo.request_json("https://zenodo.org/api/records/1")


if __name__ == "__main__":
    unittest.main()
