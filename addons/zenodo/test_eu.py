import unittest
from urllib.parse import parse_qs, urlsplit
from eu import AdapterError, BASE, fetch, normalize_eu, search

RECORD = {"id": 42, "metadata": {"title": "Research", "doi": "10.1234/example",
                                "communities": [{"id": "eu"}]}}


class EUCommunityTests(unittest.TestCase):
    def test_scoped_search(self):
        def request(url):
            self.assertEqual(urlsplit(url).netloc, "zenodo.org")
            self.assertEqual(parse_qs(urlsplit(url).query),
                             {"communities": ["eu"], "page": ["1"], "size": ["1"], "q": ["data & research"]})
            return {"hits": {"total": 1, "hits": [RECORD]}}
        result = search("data & research", size=1, transport=request)
        self.assertEqual(result["records"][0]["community"], "eu")

    def test_fetch_verifies_membership(self):
        def request(url):
            self.assertEqual(url, BASE + "/42")
            return RECORD
        self.assertEqual(fetch("42", transport=request)["source"], "https://zenodo.org/records/42")

    def test_reject_other_community(self):
        for communities in ([], [{"id": "other"}], None):
            with self.assertRaises(AdapterError):
                normalize_eu({"id": 42, "metadata": {"title": "Other", "communities": communities}})

    def test_reject_mismatched_id(self):
        with self.assertRaises(AdapterError):
            fetch("43", transport=lambda _: RECORD)

    def test_bounds_and_invalid_ids(self):
        for page, size in ((0, 1), (1, 11), (True, 1)):
            with self.assertRaises(ValueError):
                search("", page, size, transport=lambda _: self.fail("unexpected request"))
        with self.assertRaises(ValueError):
            fetch("https://evil.example", transport=lambda _: self.fail("unexpected request"))

    def test_empty_search(self):
        self.assertEqual(search(transport=lambda _: {"hits": {"total": 0, "hits": []}})["records"], [])

    def test_malformed_search(self):
        for payload in ({}, {"hits": {"hits": "invalid"}},
                        {"hits": {"hits": [RECORD, RECORD]}}):
            with self.assertRaises(AdapterError):
                search(size=1, transport=lambda _: payload)


if __name__ == "__main__":
    unittest.main()
