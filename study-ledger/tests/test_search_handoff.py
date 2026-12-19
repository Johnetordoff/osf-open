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
