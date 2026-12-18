"""Offline CLI tests. All OSF data is synthetic."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import call, patch

import osf_api as api
import osf_read as cli


def listing(*entries, **overrides):
    return {"id": "abc12", "results": entries, "omitted": 0, "total": len(entries),
            "next_page": None, **overrides}


folder = {"name": "code", "kind": "folder", "id": "f" * 24}
file = {"name": "data.csv", "kind": "file", "id": "a" * 24}


class CliTests(unittest.TestCase):
    def invoke(self, args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = cli.main(args.split())
        return status, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def test_public_commands(self):
        for command, args, expected in [
            ("fetch", "project abc12", {"kind": "project", "identifier": "abc12"}),
            ("study", "registration abc12", {"kind": "registration", "identifier": "abc12", "limit": 3}),
            ("search", "registration coast --compact --page 2",
             {"kind": "registration", "query": "coast", "page": 2, "limit": 5, "compact": True}),
            ("contributors", "preprint abc12_v2 --limit 1",
             {"kind": "preprint", "identifier": "abc12_v2", "limit": 1, "page": 1}),
            ("files", "project abc12 --folder-id " + folder["id"],
             {"kind": "project", "identifier": "abc12", "folder_id": folder["id"], "limit": 10, "page": 1}),
        ]:
            with self.subTest(command=command), patch.object(api, command, return_value={"ok": True}) as fn:
                self.assertEqual(self.invoke(command + " " + args), (0, {"ok": True}, ""))
                fn.assert_called_once_with(**expected)

    def test_reject_before_network(self):
        with patch.object(api._http, "open") as request:
            for arg in ["locate project abc12 ../a", "locate project abc12 a//b",
                        "locate project abc12 https://invalid.test", "locate project abc12 C:/a",
                        "locate project abc12 /b", "locate project abc12 a --max-pages 9",
                        "fetch project abc12?token=SECRET", "files project abc12 --folder-id ../b"]:
                status, body, error = self.invoke(arg)
                self.assertEqual(status, 2)
                self.assertIsNone(body)
                self.assertNotIn("SECRET", error)
            request.assert_not_called()

    def test_find_only_requested_folder_stop_early_and_pin_version(self):
        pages = [listing({"name": "other", "kind": "folder", "id": "b"*24}, next_page=2),
                 listing(folder, next_page=3), listing(file, next_page=2)]
        for row in pages:
            row["id"] = "abc12_v2"
        with patch.object(api, "files", side_effect=pages) as fetch:
            status, result, _ = self.invoke("locate preprint abc12 code/data.csv")
            self.assertEqual((status, result["entry"], result["pages"]), (0, file, 3))
            self.assertEqual(fetch.call_args_list, [
                call("preprint", "abc12", limit=10, page=1, folder_id=None),
                call("preprint", "abc12_v2", limit=10, page=2, folder_id=None),
                call("preprint", "abc12_v2", limit=10, page=1, folder_id=folder["id"]),
            ])

    def test_budget_covers_all_levels(self):
        with patch.object(api, "files", return_value=listing(folder)) as fetch:
            status, result, _ = self.invoke("locate project abc12 code/data.csv --max-pages 1")
            self.assertEqual((status, result["reason"]), (3, "page_limit"))
            fetch.assert_called_once()
        with patch.object(api, "files", return_value=listing(next_page=2)) as fetch:
            self.assertEqual(self.invoke("locate project abc12 x")[0], 3)
            self.assertEqual(fetch.call_count, 8)

    def test_missing_incomplete_and_error_are_distinct(self):
        with patch.object(api, "files", side_effect=[listing(file), listing(omitted=1), listing(total=None),
                                                    api.OSFError("Unavailable")]):
            self.assertEqual(self.invoke("locate project abc12 Data.csv")[:2],
                             (1, {"status": "missing", "pages": 1}))
            for reason in ["omitted_rows", "unconfirmed_total"]:
                status, result, _ = self.invoke("locate project abc12 x")
                self.assertEqual((status, result["reason"]), (3, reason))
            self.assertEqual(self.invoke("locate project abc12 x"), (2, None, "Unavailable\n"))

    def test_pacing_is_between_requests(self):
        with patch.object(cli.time, "monotonic", side_effect=[0, 0, .25, 1]), patch.object(cli.time, "sleep") as wait:
            handler = cli._Pace()
            for _ in range(2):
                self.assertEqual(handler.https_request("example"), "example")
            wait.assert_called_once_with(.75)

    def test_repeated_entries_and_changing_totals_never_confirm_absence(self):
        for last, reason in [(listing(file, total=2), "duplicate_id"),
                             (listing(folder, total=3), "changed_total")]:
            with patch.object(api, "files", side_effect=[listing(file, next_page=2, total=2), last]):
                status, result, _ = self.invoke("locate project abc12 unknown")
                self.assertEqual((status, result["reason"]), (3, reason))
