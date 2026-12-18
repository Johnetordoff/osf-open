"""Offline regression checks for public probes, sparse fields and the comparison CLI."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import osf_api as api
import osf_check as check


def page(kind="nodes"):
    return {"meta": {"version": "2.0"},
            "data": [{"type": kind, "id": "abc12",
                      "attributes": {"title": "Coastal study", "public": True}}],
            "links": {"next": "https://untrusted.invalid/", "meta": {"total": 9, "per_page": 2}}}


def response(raw, media="application/vnd.api+json"):
    stream = io.BytesIO(raw)
    stream.code = 200
    stream.headers = Message()
    stream.headers["Content-Type"] = media
    return stream


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.open = self.enterContext(patch.object(api._http, "open"))

    def test_compact_requests_only_summary_and_access_fields(self):
        full = page("registrations")
        full["data"].append({"type": "registrations", "id": "def34",
                             "attributes": {"public": True, "embargoed": True, "title": "private"}})
        compact = deepcopy(full)
        full["data"][0]["attributes"]["registration_responses"] = {"sensitive": "omitted"}
        self.open.side_effect = [response(json.dumps(data).encode()) for data in (full, compact)]
        result = api.search("registration", "coastal", 2)
        self.assertEqual(result, api.search("registration", "coastal", 2, compact=True))
        self.assertEqual((result["omitted"], result["next_page"]), (1, 2))
        self.assertNotIn("private", str(result))
        self.assertNotIn("sensitive", str(result))
        first, second = [call.args[0].full_url for call in self.open.call_args_list]
        self.assertNotIn("fields", first)
        self.assertEqual(second, api._BASE + check.PATHS["compact"])
        fields = set(parse_qs(urlsplit(second).query)["fields[registrations]"][0].split(","))
        self.assertTrue({"title", "public", "embargoed", "withdrawn", "date_withdrawn"} <= fields)
        self.assertNotIn("registration_responses", fields)

    def test_invalid_compact_mode_rejected_before_transport(self):
        for kind, mode in [("project", True), ("preprint", True), ("registration", 1),
                           ("registration", "yes"), ("registration", None)]:
            with self.subTest(kind=kind, mode=mode), self.assertRaises(api.OSFError):
                api.search(kind, "coastal", compact=mode)
        self.open.assert_not_called()

    def test_versions_pagination_and_changing_content(self):
        original = page()
        changed = deepcopy(original)
        changed["data"][0]["attributes"]["title"] = "New COASTAL example"
        changed["links"]["meta"]["total"] += 1
        legacy = check.contract("default", original)
        self.assertEqual(legacy, check.contract("default", changed))
        changed["meta"].update(changed["links"].pop("meta"), version="2.20")
        modern = check.contract("v220", changed)
        self.assertEqual((legacy["pagination"], modern["pagination"]), ("links.meta", "meta"))
        with self.assertRaises(ValueError):
            check.contract("v220", original)
        changed["links"]["next"] = None
        with self.assertRaises(ValueError):
            check.contract("v220", changed)
        self.open.assert_not_called()

    def test_detail_observations_omit_research_data_and_reject_malformed_links(self):
        kind, guid = check.DETAIL["registration"]
        record = {"type": kind, "id": guid, "attributes": {
            "public": True, "title": "secret", "registration_responses": {"secret": "answer"}}}
        doc = {"meta": {"version": "2.0"}, "data": record}
        observed = check.contract("registration", doc)
        self.assertIn("registration_responses", observed["attributes"])
        self.assertNotIn("secret", str(observed))
        for key in ("relationships", "links"):
            record[key] = [{"secret": "text"}]
            with self.assertRaises(ValueError):
                check.contract("registration", doc)
            del record[key]

    def test_malformed_rows_and_float_page_metadata_are_rejected(self):
        doc = page()
        doc["links"]["meta"]["per_page"] = 2.0
        with self.assertRaises(ValueError):
            check.contract("default", doc)
        doc["links"]["meta"]["per_page"] = 2
        doc["data"] = [None]
        with self.assertRaises(ValueError):
            check.contract("default", doc)

    def test_ignored_search_filter_and_sparse_fields_are_rejected(self):
        doc = page("registrations")
        attrs = doc["data"][0]["attributes"]
        attrs["registration_responses"] = {}
        with self.assertRaises(ValueError):
            check.contract("compact", doc)
        attrs["title"] = "Unrelated"
        with self.assertRaises(ValueError):
            check.contract("full", doc)

    def test_redirect_timeout_html_and_malformed_json_do_not_expose_body_or_follow_links(self):
        self.open.side_effect = [HTTPError("https://other.invalid", 302, "secret", {}, io.BytesIO(b"secret")),
                                 TimeoutError("secret"), response(b"secret", "text/html"), response(b"secret")]
        for _ in range(4):
            row, _ = check.read("project")
            self.assertIn("error", row)
            self.assertNotIn("contract", row)
            self.assertNotIn("secret", str(row))
        self.assertEqual(self.open.call_count, 4)
        for call in self.open.call_args_list:
            req = call.args[0]
            self.assertEqual((req.get_method(), req.full_url), ("GET", api._BASE + "nodes/ywsdm/"))
            self.assertFalse(req.has_header("Authorization"))

    def test_anonymous_profile_must_deny_and_never_read_a_body(self):
        self.open.side_effect = [HTTPError("url", 401, "denied", {}, io.BytesIO(b"secret")),
                                 response(b'{"profile":"secret"}')]
        self.assertEqual(check.read("anonymous")[0]["contract"], {"status": 401})
        row, payload = check.read("anonymous")
        self.assertIn("error", row)
        self.assertIsNone(payload)
        self.assertNotIn("secret", str(row))

    def test_429_stops_immediately_and_incomplete_baseline_is_refused(self):
        self.open.side_effect = HTTPError("url", 429, "secret", {"Retry-After": "42"}, io.BytesIO())
        report = check.collect()
        self.open.assert_called_once()
        self.assertEqual(report["results"]["reference"]["retry_after"], "42")
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "new.json"
            with self.assertRaises(ValueError):
                check.write_new(target, report)
            self.assertFalse(target.exists())


class ComparisonTests(unittest.TestCase):
    def test_schema_prose_type_and_route_changes_are_distinct(self):
        route = "/nodes/{node_id}/"
        attrs = {"properties": {"title": {"type": "string"}}}
        schema = {"properties": {"attributes": attrs}}
        op = {"description": "original", "responses": {"200": {"schema": schema}}}
        spec = {"swagger": "2.0", "info": {"version": "2.0"}, "host": "example.invalid",
                "basePath": "/v2", "paths": {route: {"get": op, "parameters": []}}}
        old = check.catalog(spec)
        self.assertEqual(list(old["operations"]), ["GET " + route])
        op["description"] = "rewritten"
        prose = check.differences(old, check.catalog(spec))
        self.assertEqual(len(prose), 1)
        self.assertIn("documentation", prose[0])
        attrs["properties"]["title"]["type"] = "array"
        spec["paths"][route]["delete"] = {}
        new = check.catalog(spec)
        changes = "\n".join(check.differences(old, new))
        self.assertIn("title", changes)
        self.assertIn("'string' -> 'array'", changes)
        self.assertIn("+ operations.DELETE " + route, changes)
        self.assertIn("- operations.DELETE " + route, check.differences(new, old))

    def test_diff_cli_is_offline_ignores_timing_and_detects_removal_or_missing_response(self):
        base = json.loads(check.BASELINE.read_text(encoding="utf-8"))
        run = deepcopy(base)
        run["results"]["project"].update(ms=9999, body_bytes=1)
        with tempfile.TemporaryDirectory() as folder, patch.object(api._http, "open") as transport:
            path = Path(folder) / "result.json"
            args = ["osf_check.py", "diff", "--current", str(path)]
            with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()) as output:
                check.write_new(path, run)
                with self.assertRaises(FileExistsError):
                    check.write_new(path, run)
                self.assertEqual(check.main(), 0)
                run["results"]["project"]["contract"]["attributes"].remove("title")
                path.write_text(json.dumps(run), encoding="utf-8")
                self.assertEqual(check.main(), 1)
                self.assertIn("- project.attributes.title", output.getvalue())
                del run["results"]["files"]
                path.write_text(json.dumps(run), encoding="utf-8")
                self.assertEqual(check.main(), 2)
            transport.assert_not_called()
