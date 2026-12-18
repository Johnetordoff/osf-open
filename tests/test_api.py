"""Synthetic, offline tests for the public OSF API client."""

import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import osf_api as api


def row(endpoint="registrations", guid="abc12", **attrs):
    return {"type": endpoint, "id": guid,
            "attributes": {"public": True, "title": "Example", **attrs}}


class ApiTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(api._http, "open")
        self.open = patcher.start()
        self.addCleanup(patcher.stop)

    def reply(self, data):
        self.open.return_value = io.BytesIO(json.dumps({"data": data}).encode())

    def test_title_search_encodes_user_input_and_limits_results(self):
        self.reply([row("nodes"), row("nodes", "abc13")])
        result = api.search("project", "  café & #demo  ", 1)
        self.assertEqual(len(result["results"]), 1)
        req = self.open.call_args.args[0]
        target = urlsplit(req.full_url)
        self.assertEqual((req.get_method(), target.scheme, target.netloc, target.path),
                         ("GET", "https", "api.osf.io", "/v2/nodes/"))
        self.assertEqual(parse_qs(target.query), {"filter[title][icontains]": ["café & #demo"],
                                                 "page[size]": ["1"]})
        self.assertNotIn("Authorization", req.headers)
        self.assertEqual(self.open.call_args.kwargs["timeout"], 10)

    def test_withdrawn_tombstone_does_not_break_a_search_page(self):
        tombstone = {"type": "registrations", "id": "abc14", "attributes": {"withdrawn": True}}
        self.reply([row(), tombstone, row(guid="abc15", public=False, title="withheld")])
        page = api.search("registration", "coastal")
        self.assertEqual([record["id"] for record in page["results"]], ["abc12"])
        self.assertEqual(page["omitted"], 2)
        self.assertNotIn("withheld", str(page))

    def test_invalid_input_makes_no_request(self):
        for kind, guid in [("url", "abc12"), ("project", "abc12_v2"), ("preprint", "../abc12"),
                           ("registration", "abc12?token=X"), ("project", None), ([], "abc12")]:
            with self.assertRaises(api.OSFError):
                api.fetch(kind, guid)
        for query, limit in [("", 5), ("  ", 5), ("x" * 201, 5), (None, 5),
                             ("a", 0), ("a", True), ("a", 11), ("a", 2.0)]:
            with self.assertRaises(api.OSFError):
                api.search("project", query, limit)
        self.open.assert_not_called()

    def test_versioned_preprint_and_links(self):
        item = row("preprints", "abc12_v2", data_links=["https://doi.org/10.1234/test",
                                                         "javascript:alert()", "https://u:p@host"],
                   prereg_links=["https://osf.io/def34/"])
        item["links"] = {"html": "https://osf.io/preprints/example/abc12_v2/",
                         "preprint_doi": "https://doi.org/10.1234/demo"}
        self.reply(item)
        result = api.fetch("preprint", "abc12")
        self.assertEqual(result["id"], "abc12_v2")
        self.assertEqual(result["url"], item["links"]["html"])
        self.assertEqual(result["preprint_doi"], item["links"]["preprint_doi"])
        self.assertEqual(result["data_links"], ["https://doi.org/10.1234/test"])
        self.assertEqual(result["prereg_links"], ["https://osf.io/def34/"])
        self.assertTrue(result["truncated"])
        self.open.assert_called_once()

    def test_registration_fields_are_bounded_and_omit_attachments(self):
        answers = {"method": ["a", "b"], "file": {"url": "unwanted"},
                   **{str(n): "x" * 3000 for n in range(20)}}
        self.reply(row(registration_responses=answers))
        record = api.fetch("registration", "abc12")
        values = record["registration_responses"]
        self.assertEqual(values["method"], "a\nb")
        self.assertNotIn("file", values)
        self.assertLessEqual(sum(map(len, values.values())), 16000)
        self.assertTrue(record["truncated"])
        self.assertEqual(record["url"], "https://osf.io/abc12/")

    def test_withdrawal_and_unavailable_records(self):
        self.reply(row(withdrawn=True, registration_responses={"a": "omitted"}))
        result = api.fetch("registration", "abc12")
        self.assertTrue(result["withdrawn"])
        self.assertNotIn("registration_responses", result)
        for bad in (row(public=False), row(embargoed=True), row("nodes"), row(guid="def34"),
                    None, []):
            self.reply(bad)
            with self.assertRaises(api.OSFError):
                api.fetch("registration", "abc12")

    def test_service_errors_do_not_echo_upstream_details(self):
        for code in (302, 403, 404, 429, 500):
            self.open.side_effect = HTTPError("https://example.org", code, "untrusted", {}, None)
            with self.assertRaises(api.OSFError) as error:
                api.fetch("registration", "abc12")
            self.assertNotIn("untrusted", str(error.exception))
        self.open.side_effect = TimeoutError()
        with self.assertRaises(api.OSFError):
            api.fetch("project", "abc12")

    def test_invalid_or_oversized_responses(self):
        for body in (b"not JSON", b"{}", b"x" * (api._MAX_BYTES + 1)):
            self.open.return_value = io.BytesIO(body)
            with self.assertRaises(api.OSFError):
                api.search("preprint", "example")

    def test_redirect_handler_never_follows(self):
        self.assertIsNone(api._NoRedirect().redirect_request(None, None, 302, "",
                                                             {}, "https://example.org"))


if __name__ == "__main__":
    unittest.main()
