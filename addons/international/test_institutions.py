import unittest
from urllib.parse import parse_qs, urlsplit
from institutions import (AdapterError, NoRedirect, OA, PKU, PKU_FETCH, fetch,
                          get, indexed_record, search, write_status)

WORK = "W123"
TOKYO_SOURCE = "https://openalex.org/S4306402154"
INDEXED = {"id": "https://openalex.org/" + WORK, "display_name": "公開科学",
           "locations": [{"source": {"id": TOKYO_SOURCE},
                          "landing_page_url": "https://doi.org/10.1234/example",
                          "license": "cc-by", "pdf_url": "https://private.example/file?token=x"}]}
PKU_ID = "doi:10.18170/DVN/EXAMPLE"
ITEM = {"type": "dataset", "global_id": PKU_ID, "name": "气候研究", "published_at": "2026-01-01"}
DATASET = {"status": "OK", "data": {"protocol": "doi", "authority": "10.18170",
          "identifier": "DVN/EXAMPLE", "latestVersion": {
            "versionState": "RELEASED", "versionNumber": 1, "versionMinorNumber": 0,
            "license": {"name": "CC BY 4.0"}, "termsOfUse": "Dataset conditions",
            "files": [{"dataFile": {"id": 1, "private": True}}],
            "metadataBlocks": {"citation": {"fields": [
                {"typeName": "title", "value": "气候研究"},
                {"typeName": "datasetContact", "value": "never return contact information"}]}}}}}


class InstitutionalTests(unittest.TestCase):
    def test_openalex_search_source_filter_and_unicode(self):
        def tr(url):
            self.assertEqual(urlsplit(url).netloc, "api.openalex.org")
            params = parse_qs(urlsplit(url).query)
            self.assertEqual(params["filter"], ["locations.source.id:S4306402154"])
            self.assertEqual(params["search"], ["公開科学"])
            return {"results": [INDEXED]}
        rec = search("utokyo", "公開科学", transport=tr)[0]
        self.assertEqual(rec["title"], "公開科学")
        self.assertEqual(rec["mode"], "indirect OpenAlex repository index")
        self.assertNotIn("pdf_url", str(rec))
        self.assertNotIn("private.example", str(rec))

    def test_openalex_fetch_exact_work(self):
        def tr(url):
            self.assertTrue(url.startswith(OA + "/" + WORK + "?"))
            return INDEXED
        self.assertEqual(fetch("utokyo", WORK, transport=tr)["id"], WORK)

    def test_source_mismatch_and_signed_link_fail_closed(self):
        with self.assertRaises(AdapterError):
            indexed_record("kyoto", INDEXED)
        for link in ("https://evil.example/a", "https://doi.org/10.1234/example?token=x"):
            rec = {**INDEXED, "locations": [{**INDEXED["locations"][0], "landing_page_url": link}]}
            with self.assertRaises(AdapterError):
                indexed_record("utokyo", rec)

    def test_legacy_known_handle_resolver(self):
        from institutions import landing_url
        self.assertEqual(landing_url("http://hdl.handle.net/2433/282298", ["hdl.handle.net"]),
                         "https://hdl.handle.net/2433/282298")
        self.assertIsNone(landing_url("http://hdl.handle.net/2433/282298?token=x", ["hdl.handle.net"]))
        self.assertIsNone(landing_url("http://evil.example/2433/282298", ["hdl.handle.net"]))

    def test_pku_public_search_and_utf8(self):
        def tr(url):
            self.assertEqual(urlsplit(url).path, urlsplit(PKU).path)
            self.assertEqual(parse_qs(urlsplit(url).query),
                             {"q": ["气候"], "type": ["dataset"], "per_page": ["1"]})
            return {"status": "OK", "data": {"items": [ITEM]}}
        rec = search("pku", "气候", transport=tr)[0]
        self.assertEqual(rec["id"], PKU_ID)
        self.assertNotIn("description", rec)

    def test_pku_fetch_verified_only_metadata(self):
        def tr(url):
            self.assertTrue(url.startswith(PKU_FETCH+"?"))
            self.assertEqual(parse_qs(urlsplit(url).query)["persistentId"], [PKU_ID])
            return DATASET
        rec = fetch("pku", PKU_ID, transport=tr)
        self.assertEqual(rec["license"], "CC BY 4.0")
        self.assertTrue(rec["terms_present"])
        self.assertEqual(rec["title"], "气候研究")
        self.assertNotIn("files", rec)
        self.assertNotIn("contact", str(rec))

    def test_pku_reject_drafts_or_wrong_doi(self):
        d = DATASET["data"]
        draft = {"status": "OK", "data": {**d, "latestVersion": {**d["latestVersion"], "versionState": "DRAFT"}}}
        other = {"status": "OK", "data": {**d, "identifier": "DVN/OTHER"}}
        for response in (draft, other):
            with self.assertRaises(AdapterError):
                fetch("pku", PKU_ID, transport=lambda _: response)

    def test_pku_reject_unreleased_search_result(self):
        item = {**ITEM, "published_at": None}
        with self.assertRaises(AdapterError):
            search("pku", "data", transport=lambda _: {"status": "OK", "data": {"items": [item]}})

    def test_limits_and_url_validation(self):
        for size in (0, 4, True):
            with self.assertRaises(ValueError):
                search("kyoto", "public", size, transport=lambda _: self.fail("network should not run"))
        for provider, rid in (("pku", "10.9999/private"), ("utokyo", "https://example.com")):
            with self.assertRaises(ValueError):
                fetch(provider, rid, transport=lambda _: self.fail("network should not run"))
        with self.assertRaises(ValueError):
            get("https://evil.example/api/search")
        self.assertIsNone(NoRedirect().redirect_request())

    def test_write_status_defaults_disabled_and_referrals(self):
        for provider in ("utokyo", "kyoto", "pku"):
            status = write_status(provider)
            self.assertFalse(status["remote_write"])
            self.assertEqual(status["status"], "disabled")
            self.assertTrue(status["official_submission"].startswith("https://"))
            self.assertGreaterEqual(len(status["requirements"]), 4)

    def test_no_unbounded_or_unknown_results(self):
        with self.assertRaises(AdapterError):
            search("utokyo", "public", transport=lambda _: {"results": [INDEXED, INDEXED]})
        with self.assertRaises(ValueError):
            search("unknown", "public")


if __name__ == "__main__":
    unittest.main()
