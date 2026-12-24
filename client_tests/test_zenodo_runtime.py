"""Finder for Zenodo regression checks. No network: each request must match the expected route.

Ported from scripts/zenodo_regression.test.mjs when the Finder moved to Python.
"""
import asyncio
import importlib.util
import io
import json
import subprocess
import sys
import time
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / "plugins/finder-for-zenodo/runtime.py"
spec = importlib.util.spec_from_file_location("zenodo_runtime", RUNTIME)
zenodo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zenodo)


def sample(record, author="Sample Author"):
    return {"id": record, "parent": {"id": "250", "pids": {"doi": {"identifier": "10.5281/zenodo.250"}}},
            "pids": {"doi": {"identifier": "10.5281/zenodo." + str(record)}},
            "access": {"files": "public", "record": "public"}, "versions": {"index": 2, "is_latest": True},
            "metadata": {"title": "Example", "publication_date": "2024", "creators": [{"person_or_org": {"name": author}}]},
            "files": {"enabled": True, "count": 1,
                      "entries": {"data file.csv": {"size": 8, "checksum": "md5:" + "a" * 32}}}}


def respond(data=None, status=200, headers=None, chunks=None):
    return zenodo.finder_core.Response(status, headers or {}, chunks if chunks is not None else [json.dumps(data).encode()])


class ZenodoRuntime(unittest.TestCase):
    def setUp(self):
        zenodo.resume_at = 0
        zenodo.CACHE.entries.clear()
        self.calls = []
        self.addCleanup(setattr, zenodo, "fetch", zenodo.fetch)

    def mock(self, handler):
        def fetch(url, _deadline):
            u = urllib.parse.urlsplit(url)
            self.assertEqual(u.scheme + "://" + u.netloc, "https://zenodo.org")
            self.calls.append(u)
            return handler(u)
        zenodo.fetch = fetch

    def inspect(self, record):
        return zenodo.run_tool("inspect_zenodo_record", {"record": record, "refresh": True})

    def test_concept_redirect_keeps_the_concrete_release(self):
        def handler(u):
            if u.path == "/api/records/250":
                return respond(status=302, headers={"location": "/api/records/251"}, chunks=[])
            self.assertEqual(u.path, "/api/records/251")
            return respond(sample(251))
        self.mock(handler)
        result = self.inspect("https://doi.org/10.5281/zenodo.250")
        record = result["record"]
        self.assertEqual(len(self.calls), 2)
        self.assertEqual((record["id"], record["doi"], record["conceptDoi"]), ("251", "10.5281/zenodo.251", "10.5281/zenodo.250"))
        self.assertEqual(record["versionIndex"], 2)
        self.assertIn("concept identifier", result["checks"][0])
        self.assertEqual(record["files"][0]["url"], "https://zenodo.org/records/251/files/data%20file.csv?download=1")
        uncredited = sample(251)
        del uncredited["metadata"]["creators"]
        self.assertIsNone(zenodo.record_view(uncredited, True)["creatorCount"])
        incomplete = sample(251)
        incomplete["metadata"]["creators"].append({})
        untitled = sample(251)
        del untitled["metadata"]["title"]
        for raw in (uncredited, incomplete, untitled):
            for fmt in ("bibtex", "ris"):
                with self.assertRaisesRegex(zenodo.CitationUnavailable, "incomplete"):
                    zenodo.citation(raw, fmt)
            self.assertRegex(zenodo.citation(raw, "apa"), r"10\.5281/zenodo\.251")

    def test_exact_lookups_reject_malformed_ids_mismatches_and_foreign_redirects(self):
        def handler(u):
            if u.path == "/api/records/253":
                return respond(status=302, headers={"location": "https://example.invalid/api/records/253"}, chunks=[])
            if u.path == "/api/records/254":
                return respond(sample([254]))
            return respond(sample(251))
        self.mock(handler)
        for record, message in (("252", "did not match"), ("253", "redirect"), ("254", "did not match")):
            with self.assertRaisesRegex(zenodo.PublicError, message):
                self.inspect(record)
        self.assertEqual(len(self.calls), 3)

    def test_search_keeps_valid_hits_and_distinguishes_a_lower_bound(self):
        def handler(u):
            page = int(urllib.parse.parse_qs(u.query)["page"][0])
            invalid = sample([252]) if page == 1 else {"id": 252, "metadata": {"title": " "}}
            return respond({"hits": {"hits": [sample(251), invalid],
                                     "total": {"value": "4", "relation": "eq" if page == 3 else "gte"}}})
        self.mock(handler)
        for page, expected in ((1, True), (2, None), (3, False)):
            result = zenodo.run_tool("search_zenodo", {"query": "erosion", "limit": 2, "page": page})
            self.assertEqual((result["count"], result["omittedCount"], len(result["warnings"])), (1, 1, 1))
            self.assertIs(result["hasMore"], expected)
            self.assertEqual(result["total"], 4)

    def test_hidden_and_restricted_files_are_excluded_and_incomplete_manifests_preclude_diffs(self):
        first = sample(255)
        first["files"]["entries"].update({"hidden.csv": {"access": {"hidden": True}, "size": 1},
                                          "embargoed.csv": {"access": {"embargo": {"active": True}}, "size": 2},
                                          "private.csv": {"access": "Private", "size": 3},
                                          "restricted.csv": {"restricted": True, "size": 4}})
        # Even if an upstream count matches just the public subset, the manifest is incomplete.
        view = zenodo.record_view(first, True)
        self.assertEqual([f["name"] for f in view["files"]], ["data file.csv"])
        self.assertIs(view["filesTruncated"], True)
        self.assertEqual(zenodo.record_view(dict(first, files={"enabled": False}), True)["access"], "metadata-only")
        self.mock(lambda u: respond(first if u.path.endswith("/255") else sample(256)))
        files = zenodo.run_tool("compare_zenodo_records", {"first": "255", "second": "256"})["files"]
        self.assertIn("incomplete", files["note"])
        self.assertEqual(files["matching"], [])

    def test_author_substitutions_and_conflicting_family_ids_stay_visible(self):
        second = sample(258, "Other Author")
        second["parent"]["id"] = "999"
        self.mock(lambda u: respond(sample(257) if u.path.endswith("/257") else second))
        result = zenodo.run_tool("compare_zenodo_records", {"first": "257", "second": "258"})
        self.assertIn("unconfirmed", result["relationship"])
        self.assertTrue(any("disagree" in w for w in result["warnings"]))
        self.assertEqual(next(c for c in result["changes"] if c["field"] == "creators")["second"], ["Other Author"])
        self.assertEqual(result["files"]["matching"], ["data file.csv"])

    def test_credential_shaped_search_terms_never_reach_the_network(self):
        self.mock(lambda u: self.fail("Unexpected network call"))
        for query in ("   Bearer secret", "view_only=secret", "api-key=secret", "TOKEN: private"):
            with self.assertRaisesRegex(zenodo.PublicError, "credentials"):
                zenodo.run_tool("search_zenodo", {"query": query})
        self.assertEqual(self.calls, [])

    def test_a_chunked_response_is_bounded_without_content_length(self):
        closed = []
        chunk = b" " * (1024 * 1024)
        self.mock(lambda u: zenodo.finder_core.Response(200, {}, iter([chunk] * 10), lambda: closed.append(True)))
        with self.assertRaisesRegex(zenodo.PublicError, "too large"):
            self.inspect("259")
        self.assertTrue(closed)

    def test_a_stalled_read_is_repeated_but_refusals_and_errors_are_not(self):
        replies = []

        def stall():
            raise TimeoutError("stalled")
        self.mock(lambda u: replies.pop(0)())
        replies[:] = [stall, lambda: respond(sample(251))]
        self.assertEqual(self.inspect("251")["record"]["id"], "251")
        self.assertEqual(len(self.calls), 2)
        replies[:] = [stall, stall, stall, lambda: self.fail("No fourth request")]
        with self.assertRaisesRegex(zenodo.PublicError, "timed out"):
            self.inspect("251")
        self.assertEqual(len(self.calls), 5)

        def offline():
            raise OSError("offline")
        for reply, message in ((lambda: respond(status=500, chunks=[]), "HTTP 500"),
                               (lambda: respond(status=404, chunks=[]), "did not find"),
                               (offline, "could not be reached"),
                               (lambda: respond(status=429, headers={"retry-after": "60"}, chunks=[]), "rate limit")):
            before = len(self.calls)
            replies[:] = [reply, lambda: self.fail("Unexpected repeat")]
            with self.assertRaisesRegex(zenodo.PublicError, message):
                self.inspect("251")
            self.assertEqual(len(self.calls), before + 1)

    def test_concurrent_lookups_share_one_request_and_pairs_load_together(self):
        def handler(u):
            time.sleep(0.2)
            return respond(sample(int(u.path.rsplit("/", 1)[1])))
        self.mock(handler)
        tool = zenodo.TOOLS_BY_NAME["inspect_zenodo_record"]

        async def both():
            return await asyncio.gather(zenodo.invoke(tool, {"record": "251"}), zenodo.invoke(tool, {"record": "251"}))
        results = asyncio.run(both())
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(sorted(r["lookup"]["sharedRequest"] for r in results), [False, True])
        started = time.monotonic()
        pair = zenodo.run_tool("compare_zenodo_records", {"first": "300", "second": "301"})
        self.assertLess(time.monotonic() - started, 0.35)  # Two 0.2 s reads ran together.
        self.assertEqual((pair["first"]["id"], pair["second"]["id"]), ("300", "301"))

    def test_javascript_compatible_output(self):
        # The former runtime printed JavaScript numbers, UTF-16 lengths and escaped lone surrogates.
        self.assertEqual(zenodo.to_json({"a": 2.0, "b": 1e21, "c": 1e-7, "d": "x\ud800"}),
                         '{"a":2,"b":1e+21,"c":1e-7,"d":"x\\ud800"}')
        self.assertEqual(zenodo.plain("😀" * 3, 4), "😀…")
        self.assertEqual(zenodo.keys({"b": 1, "2": 1, "1": 1}), ["1", "2", "b"])

    def test_stdio_framing(self):
        ping = lambda n: json.dumps({"jsonrpc": "2.0", "id": n, "method": "ping"}).encode()
        payload = (ping(1) + b"\r\n" + b'{"jsonrpc":"2.0","id":"\xff","method":"ping"}\n'
                   + b" " * (1024 * 1024) + ping(90) + b"\n" + ping(2))
        out = subprocess.run([sys.executable, "-I", "-B", str(RUNTIME)], input=payload,
                             capture_output=True, timeout=15, check=True).stdout
        rows = [json.loads(line) for line in out.splitlines()]
        # Replies arrive as they are ready. Match them by id, as MCP clients do.
        self.assertEqual(sorted(r["id"] for r in rows if r["id"] is not None), [1, 2])
        self.assertEqual([r["error"]["code"] for r in rows if r["id"] is None], [-32700, -32700])
        stream, sink = io.BytesIO(ping(3) + b"\n"), io.BytesIO()
        zenodo.serve(stream, sink)
        self.assertEqual(json.loads(sink.getvalue()), {"jsonrpc": "2.0", "id": 3, "result": {}})


if __name__ == "__main__":
    unittest.main()
