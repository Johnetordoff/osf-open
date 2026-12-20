"""Public DOI fixtures only. The keyword endpoint deliberately returns another hit."""
import json
import unittest
from urllib.parse import parse_qs, urlsplit

from institutions import AdapterError, uva_search

DOI = "10.18130/V3/TEST"
SOURCE = "https://doi.org/" + DOI
PATH = "/api/datasets/:persistentId/versions/:latest-published"


def release(**changes):
    record = dict(datasetPersistentId="doi:" + DOI, versionNumber=1,
                  versionMinorNumber=0, versionState="RELEASED",
                  releaseTime="2026-01-01T12:00:00Z",
                  metadataBlocks={"citation": {"fields": [
                      {"typeName": "title", "value": "Synthetic dataset"},
                      {"typeName": "author", "value": [
                          {"authorName": {"value": "Example Author"}}]}]}})
    return json.dumps({"status": "OK", "data": {**record, **changes}}).encode()


def ranked():
    return json.dumps({"status": "OK", "data": {"items": [
        {"global_id": "doi:10.18130/V3/OTHER", "name": "Similar dataset",
         "url": "https://doi.org/10.18130/V3/OTHER"}]}}).encode()


class CitationTests(unittest.TestCase):
    def test_doi_never_returns_ranked_neighbor(self):
        for query in (DOI, "doi:" + DOI, SOURCE, " DOI:" + DOI.lower() + " "):
            with self.subTest(query=query):
                calls = []

                def answer(url):
                    calls.append(urlsplit(url))
                    return release() if calls[-1].path == PATH else ranked()

                row, = uva_search(query, 1, answer)
                self.assertEqual(row["id"], "doi:" + DOI)
                self.assertEqual((row["source"], row["title"], row["version"]),
                                 (SOURCE, "Synthetic dataset", "1.0"))
                self.assertEqual(row["creators"], ["Example Author"])
                self.assertEqual(row["publication_date"], "2026-01-01T12:00:00Z")
                request, = calls
                self.assertEqual((request.scheme, request.netloc, request.path),
                                 ("https", "dataverse.lib.virginia.edu", PATH))
                self.assertEqual(parse_qs(request.query)["persistentId"][0].lower(),
                                 "doi:" + DOI.lower())
                self.assertEqual(parse_qs(request.query)["excludeFiles"], ["true"])

    def test_wrong_or_incomplete_release_then_corrected_read(self):
        for invalid in (release(datasetPersistentId="doi:10.18130/V3/OTHER"),
                        release(versionState="DRAFT"), release(versionNumber=True),
                        release(versionMinorNumber=-1), release(metadataBlocks={}),
                        release(metadataBlocks={"citation": {"fields": [
                            {"typeName": "title", "value": " "}]}}),
                        b'{"status":"ERROR"}', b'{"status":"OK","data":[]}', ranked(), b'not JSON'):
            calls = []
            with self.assertRaises(AdapterError):
                uva_search(DOI, 1, lambda url: calls.append(url) or invalid)
            self.assertEqual(len(calls), 1)
            row, = uva_search(DOI, 1, lambda _: release(versionMinorNumber=2))
            self.assertEqual((row["id"], row["version"]), ("doi:" + DOI, "1.2"))

    def test_reject_unsafe_citations_before_transport(self):
        for query in (SOURCE + "?private=1", SOURCE + "#draft", DOI + "/../file",
                      "doi:10.1234/OTHER", "https://doi.org.invalid/" + DOI,
                      "https://doi.org/" + DOI + "%2Fmore", "doi:", DOI + "\nextra"):
            with self.assertRaises(ValueError):
                uva_search(query, 1, lambda _: self.fail("unexpected transport"))

    def test_no_retry_or_keyword_fallback(self):
        calls = []

        def unavailable(url):
            calls.append(url)
            raise AdapterError("temporarily unavailable")

        with self.assertRaises(AdapterError):
            uva_search(DOI, 1, unavailable)
        self.assertEqual(len(calls), 1)
        self.assertEqual(urlsplit(calls[0]).path, PATH)

    def test_keywords_keep_ranked_search(self):
        calls = []
        row, = uva_search("river & coast", 3, lambda url: calls.append(urlsplit(url)) or ranked())
        self.assertEqual(row["title"], "Similar dataset")
        request, = calls
        self.assertEqual(request.path, "/api/search")
        self.assertEqual(parse_qs(request.query),
                         {"q": ["river & coast"], "per_page": ["3"], "type": ["dataset"]})


if __name__ == "__main__":
    unittest.main()
