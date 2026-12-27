"""Check the same public search-to-record contract as the hosted worker."""
import json
import unittest
from unittest.mock import patch

import osf_api
import server


class SearchHandoffTests(unittest.TestCase):
    def test_discovery_examples_pass_the_shared_validator(self):
        for tool in server.TOOLS:
            with self.subTest(name=tool["name"]):
                args = json.loads(tool["description"].split("Example arguments ")[1])
                server.validate_arguments(tool["inputSchema"], args)

    @patch("osf_api._read")
    def test_hit_matches_exact_record_and_preserves_version(self, read):
        for kind, endpoint, guid, html in (
            ("project", "nodes", "abc12", "https://osf.io/other/"),
            ("registration", "registrations", "abc12", "https://osf.io/abc12/?share=secret"),
            ("preprint", "preprints", "abc12_v2", "https://osf.io/preprints/osf/abc12/"),
        ):
            with self.subTest(kind=kind):
                item = {"type": endpoint, "id": guid, "attributes": {"public": True}, "links": {"html": html}}
                read.side_effect = [{"data": [item]}, {"data": item}, {"data": item}]
                hit = osf_api.search(kind, "Test")["results"][0]
                self.assertEqual(hit["lookup"], {"kind": kind, "identifier": guid})
                self.assertEqual(hit["url"], f"https://osf.io/{guid}/")
                self.assertEqual(osf_api.fetch(**hit["lookup"])["id"], guid)
                self.assertEqual(osf_api.fetch(kind, hit["url"])["id"], guid)
                read.assert_called_with(f"{endpoint}/{guid}/")

    @patch("osf_api._read")
    def test_malformed_public_rows_cannot_mask_good_hits_or_fake_a_success(self, read):
        item = {"type": "nodes", "id": "abc12", "attributes": {"public": True}}
        bad = [dict(item, id="../bad"), dict(item, type="preprints")]
        read.side_effect = [{"data": bad}, {"data": [*bad, item], "links": {"next": "ignored"}}]
        with self.assertRaises(osf_api.OSFError):
            osf_api.search("project", "Test")
        page = osf_api.search("project", "Test")
        self.assertEqual((len(page["results"]), page["omitted"], page["next_page"]), (1, 2, 2))
        self.assertEqual(read.call_count, 2)

    @patch("osf_api._read")
    def test_collection_urls_stop_locally(self, read):
        for path in ("registries/", "preprints", "registrations/"):
            with self.assertRaises(osf_api.OSFError):
                osf_api.fetch("project", "https://osf.io/" + path)
        read.assert_not_called()

    @patch("osf_api._read")
    def test_duplicate_visibility_and_citation_conflicts_block_only_the_affected_version(self, read):
        good = {"type": "preprints", "id": "paper_v2",
                "attributes": {"public": True, "title": "Fixture", "doi": "10.1234/test"}}
        other = dict(good, id="paper_v1")
        for changed in ({"public": False}, {"embargoed": True}, {"withdrawn": True},
                        {"date_withdrawn": "2026-01-01"}, {"doi": "10.1234/other"}, {"title": "Wrong title"}):
            conflict = dict(other, id="PAPER_V1", attributes={**other["attributes"], **changed})
            for pair in ([other, conflict], [conflict, other]):
                read.return_value = {"data": [*pair, good, good]}
                page = osf_api.search("preprint", "Fixture")
                self.assertEqual([hit["id"] for hit in page["results"]], ["paper_v2"])
                self.assertEqual(page["omitted"], 3)
        read.return_value = {"data": [other, dict(other, attributes={"withdrawn": True})]}
        with self.assertRaises(osf_api.OSFError):
            osf_api.search("preprint", "Fixture", limit=1)
        file = {"id": "abc123" * 4, "type": "files",
                "attributes": {"provider": "osfstorage", "name": "data.csv", "kind": "file"}}
        read.side_effect = [{"data": [good, other]}, {"data": good}, {"data": good}, {"data": [file]}]
        hit, previous = osf_api.search("preprint", "Fixture")["results"]
        self.assertEqual(previous["id"], "paper_v1")
        detail = osf_api.fetch(**hit["lookup"])
        self.assertEqual((detail["id"], detail["doi"], detail["url"]),
                         ("paper_v2", "10.1234/test", "https://osf.io/paper_v2/"))
        files = osf_api.files(**hit["lookup"])
        self.assertEqual((files["id"], files["results"][0]["name"]), ("paper_v2", "data.csv"))
        self.assertIn("preprints/paper_v2/files/osfstorage/", read.call_args.args[0])
        self.assertEqual(read.call_count, 17)
