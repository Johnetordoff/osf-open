"""Offline equivalence and request budget tests for study()."""

import unittest
from unittest.mock import call, patch

import osf_api as api


def record(endpoint="nodes", guid="abc12", **attrs):
    return {"data": {"type": endpoint, "id": guid,
                     "attributes": {"public": True, "title": "Example", **attrs}}}


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.read = self.enterContext(patch.object(api, "_read"))

    def test_same_output_as_three_calls_with_two_fewer_parent_reads(self):
        people = {"data": [{"type": "contributors", "attributes": {
            "unregistered_contributor": "Sample", "bibliographic": True}}, None],
            "links": {"next": "https://other.test/", "meta": {"total": 5}}}
        files = {"data": [{"type": "files", "id": "a" * 24, "attributes": {
            "kind": "file", "provider": "osfstorage", "name": "notes.txt"}}],
            "meta": {"total": 1}}
        for kind, endpoint, resolved in [
                ("project", "nodes", "abc12"), ("registration", "registrations", "abc12"),
                ("preprint", "preprints", "abc12_v2")]:
            with self.subTest(kind=kind):
                parent = record(endpoint, resolved)
                self.read.reset_mock()
                self.read.side_effect = [parent, parent, people, parent, files]
                expected = {"record": api.fetch(kind, "abc12"),
                            "contributors": api.contributors(kind, "abc12", 3),
                            "files": api.files(kind, "abc12", 3)}
                self.assertEqual(self.read.call_count, 5)

                self.read.reset_mock()
                self.read.side_effect = [parent, people, files]
                result = api.study(kind, "https://osf.io/abc12/")
                self.assertEqual(result, expected)
                self.assertEqual(result["contributors"]["next_page"], 2)
                self.assertEqual(result["contributors"]["omitted"], 1)
                self.assertEqual(result["files"]["total"], 1)
                self.assertEqual(self.read.call_args_list, [
                    call(f"{endpoint}/abc12/"),
                    call(f"{endpoint}/{resolved}/contributors/?embed=users&page%5Bsize%5D=3"),
                    call(f"{endpoint}/{resolved}/files/osfstorage/?page%5Bsize%5D=3"),
                ])

    def test_fresh_parent_check_for_every_call(self):
        self.read.side_effect = [record(), {"data": []}, {"data": []}, record(public=False)]
        api.study("project", "abc12", limit=1)
        with self.assertRaises(api.OSFError):
            api.study("project", "abc12", limit=1)
        self.assertEqual(self.read.call_count, 4)
        self.read.assert_called_with("nodes/abc12/")

    def test_unavailable_parent_or_different_version_blocks_both_listings(self):
        for attrs in [{"withdrawn": True}, {"date_withdrawn": "2026-01-01"},
                      {"public": False}, {"embargoed": True}, {"guid": "abc12_v3"}]:
            self.read.reset_mock()
            self.read.return_value = record("preprints", **{"guid": "abc12_v2", **attrs})
            with self.assertRaises(api.OSFError):
                api.study("preprint", "abc12_v2")
            self.read.assert_called_once_with("preprints/abc12_v2/")

    def test_invalid_input_never_issues_requests(self):
        for args in [("project", "abc12", True), ("project", "abc12", 11),
                     ("project", "abc12", 0), ("project", "https://osf.io/abc12/?view_only=x"),
                     ("unknown", "abc12")]:
            with self.assertRaises(api.OSFError):
                api.study(*args)
        self.read.assert_not_called()

    def test_listing_failure_aborts_the_study(self):
        self.read.side_effect = [record(), api.OSFError("Unavailable")]
        with self.assertRaisesRegex(api.OSFError, "Unavailable"):
            api.study("project", "abc12")
        self.assertEqual(self.read.call_count, 2)

    def test_top_level_pagination_counts_are_checked_and_zero_is_valid(self):
        for total, expected in [(0, 0), (14, 14), (None, 8), (True, 8), (-1, 8), ("4", 8)]:
            self.read.return_value = {"data": [], "meta": {"total": total},
                                      "links": {"meta": {"total": 8}}}
            self.assertEqual(api.search("project", "example")["total"], expected)

    def test_bound_answer_keys_and_text_together(self):
        answers = {str(i) * 128: "x" * 2000 for i in range(8)}
        self.read.return_value = record("registrations", registration_responses=answers)
        result = api.fetch("registration", "abc12")
        self.assertTrue(result["truncated"])
        self.assertEqual(sum(len(k) + len(v) for k, v in result["registration_responses"].items()), 16000)

    def test_hide_sensitive_fragments_and_keep_public_anchors(self):
        base = "https://example.org/study"
        links = [base + suffix for suffix in ("#access_token=secret", "#x?token=secret",
                 "#access_token%3Dsecret", "?refresh_token=secret", "#methods")]
        self.read.return_value = record("preprints", data_links=links)
        result = api.fetch("preprint", "abc12")
        self.assertEqual(result["data_links"], [base + "#methods"])
        self.assertTrue(result["truncated"])
