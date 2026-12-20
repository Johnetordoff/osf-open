import unittest
import json
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.error import URLError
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

    def test_pku_timeout_is_bounded_private_and_recoverable(self):
        with patch("institutions.build_opener") as op:
            read = op.return_value.open
            for problem in (TimeoutError("private"), URLError(TimeoutError("private"))):
                read.reset_mock()
                read.side_effect = problem
                with self.assertRaisesRegex(AdapterError, "timed out") as exc:
                    fetch("pku", PKU_ID)
                self.assertNotIn("private", str(exc.exception))
                read.assert_called_once()
                self.assertEqual(read.call_args.kwargs["timeout"], 20)
            read.reset_mock()
            read.side_effect = None
            data = read.return_value.__enter__.return_value
            data.status = 200
            data.read.return_value = json.dumps(DATASET).encode()
            self.assertEqual(fetch("pku", PKU_ID)["id"], PKU_ID)
            read.assert_called_once()
            self.assertEqual(read.call_args.args[0].get_method(), "GET")
            self.assertTrue(read.call_args.args[0].full_url.startswith(PKU_FETCH + "?"))
            read.reset_mock()
            read.side_effect = URLError("private")
            with self.assertRaisesRegex(AdapterError, "unavailable"):
                fetch("kyoto", WORK)
            read.assert_called_once()
            self.assertEqual(read.call_args.kwargs["timeout"], 12)

    def test_pku_interrupted_body_stops_once_and_later_recovers(self):
        with patch("institutions.build_opener") as opener:
            read = opener.return_value.open
            response = read.return_value.__enter__.return_value
            response.status = 200
            response.read.side_effect = [TimeoutError("sensitive"), IncompleteRead(b"sensitive"),
                                         json.dumps(DATASET).encode()]
            for count, reason in enumerate(("timed out", "unavailable"), 1):
                with self.assertRaisesRegex(AdapterError, reason) as caught:
                    fetch("pku", PKU_ID)
                self.assertNotIn("sensitive", str(caught.exception))
                self.assertEqual((read.call_count, response.read.call_count), (count, count))
            recovered = fetch("pku", PKU_ID)
            self.assertEqual((recovered["id"], recovered["version"]), (PKU_ID, "1.0"))
            self.assertEqual(read.call_count, 3)

    def test_pku_release_requires_version_numbers_and_title(self):
        d = DATASET["data"]
        good = d["latestVersion"]
        for key, value in (("versionNumber", None), ("versionNumber", True),
                           ("versionMinorNumber", -1), ("versionMinorNumber", "0.0"),
                           ("versionMinorNumber", None), ("metadataBlocks", {"citation": {
                               "fields": [{"typeName": "title", "value": "  "}]}})):
            bad = {**good, key: value}
            if value is None:
                del bad[key]
            with self.subTest(field=key, value=value), self.assertRaises(AdapterError):
                fetch("pku", PKU_ID, transport=lambda _: {"status": "OK", "data": {**d, "latestVersion": bad}})
        self.assertEqual(fetch("pku", PKU_ID, transport=lambda _: DATASET)["version"], "1.0")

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


    def test_pku_nested_release_identity_must_agree_when_present(self):
        def version_response(pid):
            data = DATASET["data"]
            version = {**data["latestVersion"], "datasetPersistentId": pid}
            return {"status": "OK", "data": {**data, "latestVersion": version}}

        for pid in ("doi:10.18170/DVN/OTHER", 123):
            with self.subTest(pid=pid), self.assertRaises(AdapterError):
                fetch("pku", PKU_ID, transport=lambda _: version_response(pid))
        result = fetch("pku", PKU_ID, transport=lambda _: version_response(PKU_ID.lower()))
        self.assertEqual((result["id"], result["version"]), (PKU_ID, "1.0"))

    def test_indexed_work_requires_exact_record_link_and_substantive_title(self):
        for changed in ({"id": "https://openalex.org/other/" + WORK},
                        {"id": "https://openalex.org/?placeholder=/" + WORK},
                        {"display_name": "   "}):
            with self.subTest(changed=changed), self.assertRaises(AdapterError):
                fetch("utokyo", WORK, transport=lambda _: {**INDEXED, **changed})
        row = fetch("utokyo", WORK, transport=lambda _: INDEXED)
        self.assertEqual((row["source"], row["title"]), (INDEXED["id"], INDEXED["display_name"]))

    def test_pku_rejects_ambiguous_path_before_request(self):
        for identifier in ("10.18170/../EXAMPLE", "10.18170/DVN/../EXAMPLE",
                           "10.18170/DVN//EXAMPLE", "10.18170/DVN/"):
            with self.subTest(identifier=identifier), self.assertRaises(ValueError):
                fetch("pku", identifier, transport=lambda _: self.fail("unsafe lookup"))

    def test_pku_search_rejects_empty_title_or_invalid_publication_marker(self):
        for bad in ({"name": "   "}, {"published_at": True}, {"published_at": []},
                    {"published_at": " "}, {"global_id": "doi:10.18170/DVN/../OTHER"}):
            with self.subTest(bad=bad), self.assertRaises(AdapterError):
                search("pku", "data", transport=lambda _: {"status": "OK", "data": {"items": [{**ITEM, **bad}]}})
        found, = search("pku", "data", transport=lambda _: {"status": "OK", "data": {"items": [ITEM]}})
        self.assertEqual(found["source"], "https://doi.org/10.18170/DVN/EXAMPLE")

    def test_pku_release_refuses_multiple_title_fields(self):
        dataset = DATASET["data"]
        version = dict(dataset["latestVersion"], metadataBlocks={"citation": {"fields": [
            {"typeName": "title", "value": "First"},
            {"typeName": "title", "value": "Conflicting"}]}})
        with self.assertRaises(AdapterError):
            fetch("pku", PKU_ID, transport=lambda _: {"status": "OK", "data": {**dataset, "latestVersion": version}})
        self.assertEqual(fetch("pku", PKU_ID, transport=lambda _: DATASET)["title"], "气候研究")

    def test_both_indexed_institutions_keep_verified_link_when_bad_neighbor_exists(self):
        for provider, source, canonical in (
            ("utokyo", TOKYO_SOURCE, "https://doi.org/10.1234/example"),
            ("kyoto", "https://openalex.org/S4306401454", "https://hdl.handle.net/2433/282298"),
        ):
            for invalid in ("https://[", "https://doi.org/10.1234/test\nother",
                            "https://doi.org/10.1234/test%0Aother", "https://doi.org/.."):
                good = {"source": {"id": source}, "landing_page_url": canonical}
                rec = {**INDEXED, "locations": [{**good, "landing_page_url": invalid}, good]}
                with self.subTest(provider=provider, invalid=invalid):
                    row = fetch(provider, WORK, transport=lambda _: rec)
                    self.assertEqual([item["repository_link"] for item in row["repository_locations"]], [canonical])


if __name__ == "__main__":
    unittest.main()
