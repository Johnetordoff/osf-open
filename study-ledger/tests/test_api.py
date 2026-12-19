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

    @patch("osf_api.time.sleep")
    def test_rate_limit_retries_same_get_within_deadline(self, sleep):
        for value, seconds in (("0", 1), ("2", 2), ("Thu, 01 Jan 1970 00:00:02 GMT", 2)):
            with self.subTest(value=value):
                self.open.reset_mock()
                sleep.reset_mock()
                self.open.side_effect = [
                    HTTPError("https://example.org", 429, "", {"Retry-After": value}, None),
                    io.BytesIO(json.dumps({"data": row()}).encode()),
                ]
                with patch("osf_api.time.time", return_value=0.1), \
                        patch("osf_api.time.monotonic", side_effect=[100, 101, 101 + seconds]):
                    self.assertEqual(api.fetch("registration", "abc12")["id"], "abc12")
                sleep.assert_called_once_with(seconds)
                first, second = self.open.call_args_list
                self.assertEqual(first.args, second.args)
                self.assertEqual(first.args[0].get_method(), "GET")
                self.assertEqual(second.kwargs["timeout"], 9 - seconds)

    @patch("osf_api.time.sleep")
    def test_rate_limit_does_not_loop(self, sleep):
        self.open.side_effect = [HTTPError("https://example.org", 429, "",
                                           {"Retry-After": delay}, None) for delay in ("1", "2")]
        with self.assertRaisesRegex(api.OSFError, "in 2 seconds"):
            api.fetch("registration", "abc12")
        self.assertEqual(self.open.call_count, 2)
        sleep.assert_called_once_with(1)

    @patch("osf_api.time.sleep")
    def test_rate_limit_safely_defers_long_or_invalid_delays(self, sleep):
        for value in ("60", None, "-2", "untrusted", "9" * 10000,
                      "Thu, 99 Jan 1970 00:00:02 GMT"):
            self.open.reset_mock()
            self.open.side_effect = HTTPError("https://example.org", 429, "untrusted",
                                              {"Retry-After": value}, None)
            with self.assertRaisesRegex(api.OSFError, "rate limit") as error:
                api.fetch("registration", "abc12")
            if value == "60":
                self.assertIn("in 60 seconds", str(error.exception))
            self.assertNotIn("untrusted", str(error.exception))
            self.open.assert_called_once()
        sleep.assert_not_called()

    @patch("osf_api.time.sleep")
    def test_rate_limit_respects_exhausted_deadline(self, sleep):
        self.open.side_effect = HTTPError("https://example.org", 429, "",
                                          {"Retry-After": "2"}, None)
        with patch("osf_api.time.monotonic", side_effect=[100, 109]):
            with self.assertRaisesRegex(api.OSFError, "rate limit"):
                api.fetch("registration", "abc12")
        self.open.assert_called_once()
        sleep.assert_not_called()

    def test_search_uses_page_and_does_not_follow_osf_pagination_links(self):
        payload = {"data": [row()], "links": {"meta": {"total": 25}, "next": "https://other.test/"}}
        self.open.return_value = io.BytesIO(json.dumps(payload).encode())
        result = api.search("registration", "coastal", limit=5, page=2)
        self.assertEqual((result["page"], result["next_page"], result["total"]), (2, 3, 25))
        self.open.assert_called_once()
        self.assertEqual(parse_qs(urlsplit(self.open.call_args.args[0].full_url).query)["page"], ["2"])
        self.assertNotIn("other.test", str(result))

    def test_public_record_urls_only_route_to_known_api_paths(self):
        for kind, endpoint, path, guid in [
                ("project", "nodes", "abc12/overview/", "abc12"),
                ("registration", "registrations", "registries/example/abc12/", "abc12"),
                ("registration", "registrations", "registrations/abc12", "abc12"),
                ("preprint", "preprints", "preprints/example/abc12_v2", "abc12_v2")]:
            self.reply(row(endpoint, guid))
            api.fetch(kind, "https://osf.io/" + path)
            self.assertEqual(self.open.call_args.args[0].full_url,
                             f"https://api.osf.io/v2/{endpoint}/{guid}/")

    def test_returned_api_urls_round_trip_for_each_kind(self):
        for kind, endpoint, guid in [("project", "nodes", "abc12"),
                                     ("registration", "registrations", "abc12"),
                                     ("preprint", "preprints", "abc12_v2")]:
            with self.subTest(kind=kind):
                self.reply([row(endpoint, guid)])
                hit = api.search(kind, "example")["results"][0]
                self.reply(row(endpoint, guid))
                self.assertEqual(api.fetch(kind, hit["api_url"])["id"], guid)
                self.assertEqual(self.open.call_args.args[0].full_url,
                                 f"https://api.osf.io/v2/{endpoint}/{guid}/")

    def test_registration_doi_only_requests_the_public_record(self):
        for value in ("10.17605/OSF.IO/ABC12", "https://doi.org/10.17605/osf.io/abc12/"):
            with self.subTest(value=value):
                self.open.reset_mock()
                self.reply(row())
                api.fetch("registration", value)
                self.open.assert_called_once()
                self.assertEqual(self.open.call_args.args[0].full_url,
                                 "https://api.osf.io/v2/registrations/abc12/")

    def test_invalid_typed_urls_and_dois_stay_local(self):
        link = "https://api.osf.io/v2/registrations/abc12/"
        doi = "10.17605/OSF.IO/abc12"
        for kind, value in [
                ("project", link), ("preprint", link), ("project", doi), ("preprint", doi),
                ("registration", link + "?view_only=hidden"), ("registration", link + "#hidden"),
                ("registration", link.replace("api.", "user@api.")),
                ("registration", link.replace("osf.io", "osf.io.example")),
                ("registration", link.replace("abc12", "abc12_v1")),
                ("preprint", "https://api.osf.io/v2/preprints/abc12_v0/"),
                ("registration", doi + "_v1"), ("registration", doi + "?token=hidden"),
                ("registration", doi.replace("17605", "31234"))]:
            with self.subTest(kind=kind, value=value):
                with self.assertRaises(api.OSFError) as error:
                    api.fetch(kind, value)
                self.assertNotIn("hidden", str(error.exception))
        self.open.assert_not_called()

    def test_unsafe_urls_and_listing_parameters_never_leave_client(self):
        for value in ["http://osf.io/abc12", "https://user@osf.io/abc12", "https://osf.io:443/abc12",
                      "https://osf.io/abc12?view_only=private", "https://osf.io/abc12#secret",
                      "https://osf.io/abc12/../def34", "https://osf.io/abc12%2f",
                      "https://osf.io.evil.test/abc12", "https://osf.io/preprints/test/abc12"]:
            with self.assertRaises(api.OSFError):
                api.fetch("project", value)
        for folder in ["abc", "../folder", "A" * 24, 1, ""]:
            with self.assertRaises(api.OSFError):
                api.files("project", "abc12", folder_id=folder)
        for page in [True, 0, -1, 1001, "2"]:
            with self.assertRaises(api.OSFError):
                api.contributors("registration", "abc12", page=page)
        self.open.assert_not_called()

    def test_files_resolve_parent_and_exclude_unsafe_links_and_extra_fields(self):
        folder, item = "f" * 24, "a" * 24
        parent = row("preprints", "abc12_v2")
        file = row("files", item, name="article.pdf", kind="file", size=100,
                   provider="osfstorage", checkout="hidden")
        file["links"] = {"html": "https://other.test/", "delete": "hidden",
                         "download": f"https://osf.io/download/{item}/"}
        child = row("files", "b" * 24, name="supplements", kind="folder", provider="osfstorage")
        child["links"] = {"download": "https://osf.io/download/hidden/"}
        self.open.side_effect = [io.BytesIO(json.dumps({"data": data}).encode())
                                 for data in [parent, [file, child, row("files", "../bad")]]]
        result = api.files("preprint", "abc12", folder_id=folder, page=3)
        self.assertEqual(self.open.call_count, 2)
        self.assertEqual(result["api_url"], self.open.call_args.args[0].full_url)
        self.assertEqual(urlsplit(result["api_url"]).path,
                         f"/v2/preprints/abc12_v2/files/osfstorage/{folder}/")
        self.assertEqual(result["id"], "abc12_v2")
        self.assertEqual(result["omitted"], 1)
        self.assertEqual(result["results"][0]["download_url"], file["links"]["download"])
        self.assertEqual(result["results"][0]["url"], f"https://api.osf.io/v2/files/{item}/")
        self.assertNotIn("download_url", result["results"][1])
        self.assertNotIn("hidden", str(result))
        self.assertNotIn("other.test", str(result))

    def test_contributors_expose_only_attribution_fields_in_api_order(self):
        member = row("contributors", "abc12-def34", bibliographic=True, permission="hidden")
        member["embeds"] = {"users": {"data": row("users", "def34", full_name="A. User", email="hidden")}}
        unregistered = row("contributors", unregistered_contributor="B. Example", bibliographic=False)
        self.open.side_effect = [io.BytesIO(json.dumps({"data": data}).encode())
                                 for data in [row(), [member, unregistered, None]]]
        result = api.contributors("registration", "abc12", limit=5)
        self.assertEqual(result["results"], [
            {"name": "A. User", "bibliographic": True, "id": "def34", "url": "https://osf.io/def34/"},
            {"name": "B. Example", "bibliographic": False, "id": None, "url": None},
        ])
        self.assertEqual(result["omitted"], 1)
        self.assertIsNone(result["next_page"])
        self.assertIsNone(result["total"])
        self.assertNotIn("hidden", str(result))
        self.assertEqual(parse_qs(urlsplit(result["api_url"]).query), {"embed": ["users"], "page[size]": ["5"]})

    def test_unavailable_or_withdrawn_parents_block_listings(self):
        for attrs in [{"withdrawn": True}, {"embargoed": True}, {"public": False}]:
            for fn in [api.files, api.contributors]:
                self.open.reset_mock()
                self.reply(row(**attrs))
                with self.assertRaises(api.OSFError):
                    fn("registration", "abc12")
                self.open.assert_called_once()

    def test_file_links_must_belong_to_parent(self):
        file_id = "a" * 24
        item = row("files", file_id, name="public.csv", provider="osfstorage", kind="file")
        own = f"https://osf.io/abc12/files/osfstorage/{file_id}"
        item["links"] = {"html": own}
        wrong = {**item, "links": {"html": own.replace("abc12", "xyz12")}}
        self.open.side_effect = [io.BytesIO(json.dumps({"data": data}).encode())
                                 for data in [row(), [item, wrong]]]
        result = api.files("registration", "abc12")
        self.assertEqual(result["results"][0]["url"], own)
        self.assertEqual(result["results"][1]["url"], f"https://api.osf.io/v2/files/{file_id}/")

    def test_link_fields_omit_view_only_tokens(self):
        self.reply(row(data_links=["https://osf.io/abc12/?view_only=hidden"]))
        result = api.fetch("registration", "abc12")
        self.assertEqual(result["data_links"], [])
        self.assertTrue(result["truncated"])

    def test_redirect_handler_never_follows(self):
        self.assertIsNone(api._NoRedirect().redirect_request(None, None, 302, "",
                                                             {}, "https://example.org"))


if __name__ == "__main__":
    unittest.main()
