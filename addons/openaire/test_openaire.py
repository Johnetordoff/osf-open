import unittest
from http.client import IncompleteRead
from unittest.mock import patch
import openaire
from urllib.parse import urlsplit, parse_qs
from openaire import AdapterError, BASE, NoRedirect, fetch, normalize, request_json, search

ID = "doi_dedup___::a55b42c0d32a4a24cf99e621623d110e"
RECORD = {"id": ID, "mainTitle": "公開科学 开放科学", "type": "publication",
          "pids": [{"scheme": "doi", "value": "10.1234/example"},
                   {"scheme": "orcid", "value": "0000-0000"}],
          "authors": [{"fullName": "研究者"}], "publicationDate": "2026-01-01"}


class OpenAIRETests(unittest.TestCase):
    def test_search_encoding(self):
        def transport(url):
            self.assertEqual(urlsplit(url).netloc, "api.openaire.eu")
            self.assertEqual(parse_qs(urlsplit(url).query), {"search": ["科学 & data"], "page": ["1"], "pageSize": ["1"]})
            return {"header": {"numFound": 1}, "results": [RECORD]}
        result = search("科学 & data", size=1, transport=transport)
        self.assertEqual(result["records"][0]["title"], RECORD["mainTitle"])
        self.assertEqual(result["total"], 1)

    def test_fetch(self):
        def transport(url):
            self.assertEqual(url, BASE + "/" + ID)
            return RECORD
        self.assertEqual(fetch(ID, transport=transport)["source"], BASE + "/" + ID)

    def test_reject_arbitrary_url(self):
        for val in ("https://evil.example/a", "../bad", "abc::a/b", "abc::a?evil=1"):
            with self.assertRaises(ValueError):
                fetch(val, transport=lambda u: self.fail("unexpected request"))
        with self.assertRaises(ValueError):
            request_json("https://evil.example/")

    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request())

    def test_bounds(self):
        for page, size in ((0, 1), (101, 1), (1, 11), (True, 1), (1, 0)):
            with self.assertRaises(ValueError):
                search("public", page, size, transport=lambda u: self.fail("unexpected request"))
        with self.assertRaises(ValueError):
            search(" " * 10)
        with self.assertRaises(ValueError):
            search("a" * 201)

    def test_normalize_attribution(self):
        result = normalize(RECORD)
        self.assertEqual(result["provider"], "OpenAIRE Graph")
        self.assertIn("CC BY", result["metadata_license"])
        self.assertEqual(result["doi_links"], ["https://doi.org/10.1234/example"])
        self.assertEqual(result["authors"], ["研究者"])

    def test_invalid_or_mismatched_record(self):
        for rec in ({}, {**RECORD, "mainTitle": ""}, {**RECORD, "id": "bad"}, {**RECORD, "pids": {}}):
            with self.assertRaises(AdapterError):
                normalize(rec)
        with self.assertRaises(AdapterError):
            fetch(ID, transport=lambda _: {**RECORD, "id": "other::abc"})

    def test_malformed_or_excess_search_results(self):
        for payload in ({}, {"header": {}, "results": []},
                        {"header": {"numFound": -1}, "results": []},
                        {"header": {"numFound": 2}, "results": [RECORD, RECORD]}):
            with self.assertRaises(AdapterError):
                search("public", size=1, transport=lambda _: payload)

    def test_empty_results(self):
        actual = search("nonexistent", transport=lambda _: {"header": {"numFound": 0}, "results": []})
        self.assertEqual(actual["records"], [])

    def test_dropped_response_is_a_connection_error(self):
        with patch("openaire.build_opener") as opener:
            reply = opener.return_value.open.return_value.__enter__.return_value
            reply.status = 200
            reply.read.side_effect = IncompleteRead(b"")
            with self.assertRaisesRegex(AdapterError, "connection unavailable"):
                openaire.request_json(BASE)


if __name__ == "__main__":
    unittest.main()
