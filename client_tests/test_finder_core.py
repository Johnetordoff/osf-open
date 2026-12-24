"""Shared repository Finder runtime checks. No network: transport and clocks are substituted.

Ported from scripts/finder_evidence.test.mjs and scripts/finder_runtime.test.mjs for
scripts/finders/finder_core.py, the standard-library core of the repository Finders.
"""
import asyncio
import datetime
import importlib.util
import json
import re
import subprocess
import sys
import textwrap
import threading
import time
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "scripts/finders"
sys.path.insert(0, str(CORE))
import finder_core as core  # noqa: E402

# The Zenodo Finder keeps its own dispatcher. Load a private copy for the protocol checks.
_spec = importlib.util.spec_from_file_location("zenodo_runtime_core_checks", ROOT / "plugins/finder-for-zenodo/runtime.py")
zenodo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(zenodo)


def run(coro):
    return asyncio.run(coro)


def returning(value):
    async def load():
        return value
    return load


def js_line_starts(text, prefix):
    """Count matches of /^prefix/gm: JavaScript lines also end at CR, U+2028 and U+2029."""
    return len(re.findall(r"(?:^|(?<=[\n\r\u2028\u2029]))" + re.escape(prefix), text))


def edit_draft(record, repository, changes):
    return core.prepare_draft(changes)(record, repository)


def respond(data=None, status=200, headers=None, text=None):
    body = text if text is not None else (json.dumps(data) if data is not None else "")
    return core.Response(status, headers or {}, [body.encode()] if body else [])


REFERENCE = {
    "id": "example.1", "title": "Field observations", "authors": ["Lee, K.", "Coastal Science and Society"],
    "authorCount": 2, "version": 2, "date": "2026-04-07", "publisher": "Test Press", "license": "CC0",
    "doi": "10.1234/example.1", "url": "https://doi.org/10.1234/example.1",
}


class Evidence(unittest.TestCase):
    def test_cache_hits_exact_expiry_refresh_and_failed_refresh(self):
        async def body():
            tick, n = [1000], [0]
            cache = core.RecordCache(ttl_ms=15, max_entries=2, now=lambda: tick[0])

            async def load():
                n[0] += 1
                return {"number": n[0]}
            a = await cache.get("x", load)
            self.assertIs(a["lookup"]["cacheHit"], False)
            self.assertEqual(a["value"]["number"], 1)
            tick[0] += 14
            b = await cache.get("x", load)
            self.assertIs(b["lookup"]["cacheHit"], True)
            self.assertEqual(b["lookup"]["ageMs"], 14)
            tick[0] += 1
            self.assertEqual((await cache.get("x", load))["value"]["number"], 2)
            self.assertEqual((await cache.get("x", load, True))["value"]["number"], 3)

            async def fail():
                raise RuntimeError("failed")
            with self.assertRaisesRegex(RuntimeError, "failed"):
                await cache.get("x", fail, True)
            self.assertIs((await cache.get("x", load))["lookup"]["cacheHit"], False)
        run(body())

    def test_cache_bounds_memory_and_evicts_least_recently_used(self):
        async def body():
            cache = core.RecordCache(max_entries=2, max_bytes=30)

            def get(key):
                return cache.get(key, returning({"identifier": key}))
            for key in ("a", "b", "a", "c"):
                await get(key)
            self.assertIs((await get("a"))["lookup"]["cacheHit"], True)
            self.assertIs((await get("b"))["lookup"]["cacheHit"], False)
            big = returning({"data": "x" * 100})
            self.assertIs((await cache.get("big", big))["lookup"]["cacheHit"], False)
            self.assertIs((await cache.get("big", big))["lookup"]["cacheHit"], False)
        run(body())

    def test_public_draft_references_usable_and_contact_details_excluded(self):
        core.validate_draft_changes({"notes": "Compare https://doi.org/10.1234/example with the previous edition."})
        for value in ["name@example.invalid", "view_only: private", "client-secret=private",
                      "https://example.invalid/file?X-Amz-Signature=private"]:
            with self.assertRaisesRegex(ValueError, "invalid"):
                core.validate_draft_changes({"creators": ["Public Name", value]})
            with self.assertRaisesRegex(ValueError, "invalid"):
                core.validate_draft_changes({"notes": value})

    def test_draft_edits_are_reversible_and_keep_source_identity(self):
        record = {"id": "fixture", "title": "Original", "doi": "10.1234/fixture", "url": "https://doi.org/10.1234/fixture",
                  "authors": ["Source Author"], "authorCount": 2, "published": "2024-01-01", "license": "CC0", "version": "2"}
        before = json.dumps(record)
        edited = edit_draft(record, "Fixture", {"title": "Edited", "notes": "Local annotation"})
        self.assertEqual(edited["source"]["citation"]["title"], "Original")
        self.assertEqual(edited["draft"]["title"], "Edited")
        self.assertEqual(edited["draft"]["creatorCount"], 2)
        self.assertEqual(edited["draft"]["doi"], record["doi"])
        self.assertEqual(edited["source"]["access"]["reportedLicense"], "CC0")
        self.assertEqual(json.dumps(record), before)
        self.assertEqual(edit_draft(record, "Fixture", {})["draft"]["title"], "Original")
        self.assertIsNone(edit_draft(record, "Fixture", {"publicationDate": None})["draft"]["year"])
        for changes in ({"license": "changed"}, {"publicationDate": "2024-02-30"}, {"creators": ["token: secret"]},
                        {"notes": "x" * 1001}):
            with self.assertRaisesRegex(ValueError, "invalid"):
                core.validate_draft_changes(changes)

    def test_draft_exports_apply_edits_and_label_provenance_without_notes(self):
        draft = edit_draft(REFERENCE, "Fixture", {"title": "Updated & checked", "publicationDate": "2024-02-29",
                                                   "creators": ["Muñoz, Ana", "Research and Development"],
                                                   "publisher": "Test Labs", "notes": "Do not copy this note"})
        bibtex, ris = draft["draftExports"]["bibtex"], draft["draftExports"]["ris"]
        self.assertRegex(bibtex, r"title = \{\{Updated \\& checked\}\}")
        self.assertRegex(bibtex, r"author = \{\{Muñoz, Ana\} and \{Research and Development\}\}")
        self.assertRegex(ris, r"AU  - Muñoz, Ana\r\nAU  - Research and Development")
        for text in (bibtex, ris):
            self.assertTrue("Test Labs" in text and "2024" in text and REFERENCE["doi"] in text)
            self.assertRegex(text, "Unverified local draft")
            self.assertNotRegex(text, "Do not copy this note|Field observations|Test Press")
        for fmt in ("bibtex", "ris"):
            out = core.cite_record(REFERENCE, "Fixture", fmt)
            self.assertEqual(out["format"], fmt)
            self.assertTrue("Field observations" in out["citation"] and "Test Press" in out["citation"])
            self.assertNotRegex(out["citation"], "Unverified local draft")
        with self.assertRaisesRegex(core.FinderError, "invalid"):
            core.cite_record(REFERENCE, "Fixture", "invalid")

    def test_source_fields_cannot_insert_ris_tags_or_end_bibtex_records(self):
        malicious = dict(REFERENCE, title="quoted }},\r\n@misc{another, \\\\input{bad}\\u2028%$#_^~",
                         authors=["Author\r\nER  - \nTY  - FAKE", "Group\u2028AU  - Other"])
        bib = core.cite_record(malicious, "Fixture", "bibtex")["citation"]
        ris = core.cite_record(malicious, "Fixture", "ris")["citation"]
        self.assertEqual(js_line_starts(bib, "@"), 1)
        self.assertRegex(bib, r"\\textbraceright\{\}")
        self.assertNotRegex(bib, r"\\input\{")
        self.assertEqual(js_line_starts(ris, "TY  - "), 1)
        self.assertEqual(js_line_starts(ris, "ER  - "), 1)
        self.assertEqual(js_line_starts(ris, "AU  - "), 2)
        for notes in ["  Bearer example", "?view_only = private", "bad\u2028TI  - title", "bad\u0085line"]:
            with self.assertRaisesRegex(ValueError, "invalid"):
                core.validate_draft_changes({"notes": notes})

    def test_machine_exports_need_title_and_complete_attribution(self):
        cut = dict(REFERENCE, authorCount=5)
        partial = edit_draft(cut, "Fixture", {"creators": list(REFERENCE["authors"])})
        self.assertEqual(partial["draft"]["creatorCount"], 5)
        self.assertEqual(partial["draftExports"], {"bibtex": None, "ris": None})
        self.assertTrue(any("complete list" in w for w in partial["warnings"]))
        self.assertIsNone(core.cite_record(cut, "Fixture", "bibtex")["citation"])
        self.assertIsNone(edit_draft(REFERENCE, "Fixture", {"title": None})["draftExports"]["ris"])
        self.assertIsNone(edit_draft(REFERENCE, "Fixture", {"creators": []})["draftExports"]["bibtex"])
        fixed = edit_draft(cut, "Fixture", {"creators": ["Corrected Author"]})
        self.assertEqual(fixed["draft"]["creatorCount"], 1)
        self.assertRegex(fixed["draftExports"]["ris"], "AU  - Corrected Author")
        self.assertIsNone(edit_draft(cut, "Fixture", {})["draftExports"]["bibtex"])
        self.assertIsNone(core.research_brief({"authors": "bad", "authorCount": -1}, "Fixture")["citation"]["creatorCount"])

    def test_comparison_detects_reordered_authors_and_truncated_prefixes(self):
        def status(a, b, field):
            return next(row for row in core.compare_records(a, b, "Fixture")["comparison"] if row["field"] == field)["status"]
        cut = dict(REFERENCE, authorCount=7)
        self.assertEqual(status(REFERENCE, REFERENCE, "creators"), "same_reported_value")
        self.assertEqual(status(REFERENCE, dict(REFERENCE, authors=REFERENCE["authors"][::-1]), "creators"),
                         "different_reported_value")
        self.assertEqual(status(cut, REFERENCE, "creators"), "unknown")
        self.assertEqual(status(dict(cut, authors=[]), cut, "creators"), "unknown")
        self.assertEqual(status({"access": "unknown"}, {"access": "unknown"}, "fileStatus"), "unknown")
        self.assertEqual(core.compare_records({}, {}, "Fixture")["relationship"], "unknown")

    def test_unavailable_empty_and_restricted_file_lists_stay_distinct(self):
        def brief(record):
            return core.research_brief({**REFERENCE, "files": [], **record}, "Fixture")
        for withheld in ({"fileCount": None}, {"fileCount": 3, "fileStatus": "embargoed"}, {"fileCount": 0, "access": "restricted"}):
            access = brief(withheld)["access"]
            self.assertIsNone(access["listedFiles"])
            self.assertIsNone(access["filesPartial"])
        empty = brief({"fileCount": 0})
        self.assertEqual(empty["access"]["listedFiles"], 0)
        self.assertIs(empty["access"]["filesPartial"], False)
        partial = brief({"fileCount": 5, "files": [{"restricted": True}, {"restricted": False}]})
        self.assertEqual(partial["access"]["restrictedFilesListed"], 1)
        self.assertIs(partial["access"]["filesPartial"], True)
        self.assertTrue(any("restricted" in w for w in partial["warnings"]))
        self.assertIsNone(brief({"fileCount": 1, "files": [{}]})["access"]["restrictedFilesListed"])

    def test_coincident_lookups_share_a_fetch_and_recover(self):
        async def body():
            tick, calls = [2000], [0]
            cache = core.RecordCache(now=lambda: tick[0])

            async def load():
                calls[0] += 1
                return {"number": calls[0]}
            responses = await asyncio.gather(*(cache.get("a", load) for _ in range(12)))
            self.assertEqual(calls[0], 1)
            self.assertEqual(sum(1 for x in responses if x["lookup"]["sharedRequest"]), 11)
            tick[0] -= 1
            self.assertEqual((await cache.get("a", load))["value"]["number"], 2)

            async def fail():
                raise RuntimeError("unavailable")
            pair = await asyncio.gather(cache.get("a", fail, True), cache.get("a", load), return_exceptions=True)
            self.assertTrue(all(isinstance(x, Exception) for x in pair))
            self.assertEqual((await cache.get("a", load))["value"]["number"], 3)
        run(body())


def zenodo_dispatcher(server_info, tools, invoke, error_message, test):
    """Install a stand-in tool list in the Zenodo module's dispatcher and undo it after the test."""
    saved = {k: getattr(zenodo, k) for k in ("TOOLS", "TOOLS_BY_NAME", "invoke", "error_message", "SERVER_INFO")}
    test.addCleanup(lambda: [setattr(zenodo, k, v) for k, v in saved.items()])
    zenodo.TOOLS, zenodo.TOOLS_BY_NAME = tools, {t["name"]: t for t in tools}
    zenodo.invoke, zenodo.error_message, zenodo.SERVER_INFO = invoke, error_message, server_info
    return zenodo.dispatch


def make_dispatch(is_zenodo, server_info, tools, invoke, error_message, test):
    if is_zenodo:
        return zenodo_dispatcher(server_info, tools, invoke, error_message, test)
    return core.dispatcher({"serverInfo": server_info, "tools": tools, "invoke": invoke, "errorMessage": error_message})


class Runtime(unittest.TestCase):
    def test_declared_and_chunked_size_limits_close_the_response(self):
        for headers in ({}, {"content-length": "9"}):
            closed = [False]

            def close():
                closed[0] = True
            response = core.Response(200, headers, [b'{"a"', b':"x"}'], close)
            with self.assertRaises(core.TooLarge):
                core.bounded_json(response, 8)
            self.assertIs(closed[0], True)

    def test_split_unicode_at_the_exact_byte_limit(self):
        data = '{"title":"海"}'.encode()
        response = core.Response(200, {}, [data[:11], data[11:]])
        self.assertEqual(core.bounded_json(response, len(data)), {"title": "海"})

    def test_both_protocol_variants_keep_discovery_notifications_and_invalid_requests(self):
        async def body(is_zenodo):
            tool = core.make_tool("read", "Read", "Read metadata", {}, [])
            calls = [0]

            async def invoke(_tool, _args):
                calls[0] += 1
                return {"count": calls[0]}
            dispatch = make_dispatch(is_zenodo, {"name": "test"}, [tool], invoke, lambda _e: "failed", self)

            def request(method, params=None, rid=0):
                return dispatch({"jsonrpc": "2.0", "id": rid, "method": method, "params": {} if params is None else params})
            supported = (await request("server/discover"))["result"]["supportedVersions"]
            self.assertEqual(len(supported), 5 if is_zenodo else 1)
            self.assertEqual((await request("initialize", {"protocolVersion": "unknown"}))["result"]["protocolVersion"], "2025-11-25")
            self.assertIsNone(await dispatch({"jsonrpc": "2.0", "method": "notifications/initialized"}))
            resources = await request("resources/list")
            if is_zenodo:
                self.assertEqual(resources["result"]["resources"], [])
            else:
                self.assertEqual(resources["error"]["code"], -32601)
            self.assertEqual((await request("tools/call", {"name": "unknown"}))["error"]["code"], -32602)
            self.assertEqual((await request("tools/call", {"name": "read"}, float("inf")))["error"]["code"], -32600)
            self.assertEqual(calls[0], 0)
            result = (await request("tools/call", {"name": "read"}))["result"]
            self.assertEqual(result["structuredContent"], {"count": 1})
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
        for is_zenodo in (False, True):
            with self.subTest(zenodo=is_zenodo):
                run(body(is_zenodo))

    def test_modern_envelopes_are_complete_without_changing_legacy_responses(self):
        async def body(is_zenodo):
            tool = core.make_tool("read", "Read", "Read metadata", {}, [])
            server_info = {"name": "test", "version": "1.0.0"}

            async def invoke(_tool, args):
                if isinstance(args, dict) and args.get("reject"):
                    raise RuntimeError("private")
                return {"ok": True}
            dispatch = make_dispatch(is_zenodo, server_info, [tool], invoke, lambda _e: "invalid arguments", self)

            def rpc(method, params=None):
                return dispatch({"jsonrpc": "2.0", "id": 1, "method": method, "params": {} if params is None else params})
            meta = {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                              "io.modelcontextprotocol/clientCapabilities": {}}}
            discover = (await rpc("server/discover"))["result"]
            self.assertEqual(discover["resultType"], "complete")
            self.assertEqual(discover["ttlMs"], 0)
            self.assertEqual(discover["cacheScope"], "private")
            self.assertEqual(discover["_meta"]["io.modelcontextprotocol/serverInfo"], server_info)
            modern_list = (await rpc("tools/list", meta))["result"]
            self.assertEqual(modern_list["resultType"], "complete")
            self.assertEqual(modern_list["ttlMs"], 0)
            self.assertEqual(modern_list["tools"], [tool])
            self.assertEqual((await rpc("tools/list"))["result"], {"tools": [tool]})
            for reject in (True, False):
                call = {"name": "read", "arguments": {"reject": reject}}
                modern = (await rpc("tools/call", dict(meta, **call)))["result"]
                self.assertEqual(modern["resultType"], "complete")
                self.assertEqual(bool(modern.get("isError")), reject)
                legacy = (await rpc("tools/call", call))["result"]
                self.assertNotIn("resultType", legacy)
                self.assertEqual(legacy["content"], modern["content"])
            if is_zenodo:
                for method, key in (("resources/list", "resources"), ("resources/templates/list", "resourceTemplates"),
                                    ("prompts/list", "prompts")):
                    result = (await rpc(method, meta))["result"]
                    self.assertEqual(result["resultType"], "complete")
                    self.assertEqual(result[key], [])
                    self.assertEqual((await rpc(method))["result"], {key: []})
        for is_zenodo in (False, True):
            with self.subTest(zenodo=is_zenodo):
                run(body(is_zenodo))

    def test_tool_validation_follows_declared_fields_and_blocks_credentials(self):
        tool = core.make_tool("read", "Read", "Read metadata", {
            "id": {"type": "string", "maxLength": 3},
            "page": {"type": "integer", "minimum": 1, "maximum": 2},
            "refresh": {"type": "boolean"}}, ["id"])
        core.validate(tool, {"id": "abc", "page": 2, "refresh": False})
        for args in ({}, {"id": "abc", "page": 3}, {"id": "abcd"}, {"id": "a", "refresh": 1}, {"id": "a", "constructor": "x"}):
            with self.assertRaises(core.PublicError):
                core.validate(tool, args)
        for query in ("  Bearer example", "api-key: example", "authorization=example", "https://example.invalid"):
            self.assertIs(core.private_query(query), True)
        self.assertIs(core.private_query("token frequency"), False)

    def test_comparison_checks_both_ids_first_and_refreshes_aliases_once(self):
        async def body():
            ids, reads = [], []

            def normalize(rid):
                ids.append(rid)
                if rid == "?":
                    raise core.FinderError("invalid")
                return re.sub("^doi:", "", rid)

            async def read(rid, refresh):
                reads.append({"id": rid, "refresh": refresh})
                return {"value": {"id": rid}, "lookup": {"cacheHit": False}}
            with self.assertRaisesRegex(core.FinderError, "invalid"):
                await core.read_pair({"first": "A", "second": "?"}, normalize, read)
            self.assertEqual(reads, [])
            first, second, _lookup = await core.read_pair({"first": "doi:A", "second": "a", "refresh": True}, normalize, read)
            self.assertEqual(ids, ["A", "?", "doi:A", "a"])
            self.assertEqual(reads, [{"id": "A", "refresh": True}])
            self.assertEqual(first, second)
        run(body())

    def test_cache_bounds_use_utf8_bytes_and_receipts_keep_retrieval_time(self):
        async def body():
            tick = [100]
            cache = core.RecordCache(now=lambda: tick[0], max_bytes=4)
            await cache.get("a", returning("é"))
            tick[0] += 1

            async def unnecessary():
                self.fail("unnecessary load")
            hit = await cache.get("a", unnecessary)
            expected = datetime.datetime.fromtimestamp(0.1, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.100Z")
            self.assertEqual(hit["lookup"]["retrievedAt"], expected)  # new Date(100).toISOString()
            self.assertEqual(hit["lookup"]["ageMs"], 1)
            await cache.get("b", returning("海"))
            self.assertIs((await cache.get("b", returning("海")))["lookup"]["cacheHit"], False)
        run(body())

    def test_draft_and_citation_formatting_agree_after_normalization(self):
        record = {"id": "A", "title": "Title", "authors": ["Author"], "authorCount": 4, "date": "2024"}
        draft = core.prepare_draft({"creators": [" Author "], "title": " Title "})(record, "Example")
        self.assertEqual(draft["changedFields"], [])
        self.assertEqual(draft["source"]["citation"]["creatorCount"], 4)
        # A no-op change to a truncated list cannot establish a complete author list.
        self.assertEqual(draft["draft"]["creatorCount"], 4)
        self.assertIsNone(draft["draftExports"]["bibtex"])
        self.assertEqual(draft["apaStyleDraft"], core.cite_record(record, "Example", "apa")["citation"])
        with self.assertRaisesRegex(ValueError, "invalid"):
            core.prepare_draft({"notes": "  Bearer example"})


PROVIDER = dict(name="PANGAEA", key="pangaea", client="pangaea.repository", prefix="10.1594", interval=0,
                # Python providers require idHelp; the Node fixture left it undefined.
                idHelp="A PANGAEA DOI.", pattern=r"10\.1594/pangaea\.[0-9]{1,12}", canonical=str.upper, title_only=True)
ID = "10.1594/PANGAEA.865017"


def fixture():
    return {"type": "dois", "id": ID, "attributes": {"state": "findable", "doi": ID, "titles": [{"title": "Fixture"}]},
            "relationships": {"client": {"data": {"id": PROVIDER["client"], "type": "clients"}}}}


class Repository(unittest.TestCase):
    """Repository options over the DataCite adapter, with fetch, now_ms and sleep substituted."""

    def setUp(self):
        self.clock = [time.time() * 1000]
        self.requests = []
        self.responses = []
        saved = core.fetch, core.now_ms, core.sleep
        self.addCleanup(lambda: setattr(core, "fetch", saved[0]) or setattr(core, "now_ms", saved[1])
                        or setattr(core, "sleep", saved[2]))
        core.now_ms = lambda: int(self.clock[0])

        async def sleep(seconds):
            # Virtual clock: a brief real wait keeps queued requests in order, then the clock
            # moves to the waiter's deadline. Real pauses are 1/100 of the virtual ones.
            target = self.clock[0] + seconds * 1000
            await asyncio.sleep(seconds / 100)
            self.clock[0] = max(self.clock[0], target)
        core.sleep = sleep

        def fetch(url, _deadline, method="GET", body=None, headers=None):
            self.requests.append({"url": url, "method": method, "at": core.now_ms()})
            reply = self.responses.pop(0) if isinstance(self.responses, list) else self.responses(url)
            if isinstance(reply, Exception):
                raise reply
            return reply
        core.fetch = fetch

    def client(self, adapter=None, **overrides):
        base = core.datacite_provider(**dict(PROVIDER, **overrides))
        dispatch = core.dispatcher(core.repository_options(dict(base, **(adapter or {}))))

        async def call(operation, args):
            reply = await dispatch({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                                    "params": {"name": "pangaea_" + operation, "arguments": args}})
            return reply["result"]
        return call

    def test_empty_page_stays_distinct_from_unverifiable_page(self):
        def parse(x):
            return x
        empty = core.search_page({"rows": [], "parse": parse, "total": 0}, 1, 3)
        self.assertIs(empty["hasMore"], False)
        self.assertEqual(empty["count"], 0)
        with self.assertRaisesRegex(core.FinderError, "schema"):
            core.search_page({"rows": [None, {}, False], "parse": parse}, 1, 3)
        ok = {"id": ID, "title": "Fixture", "url": "https://doi.org/" + ID}
        partial = core.search_page({"rows": [None, ok], "parse": parse}, 1, 3)
        self.assertIsNone(partial["hasMore"])
        self.assertEqual(partial["omittedCount"], 1)
        self.assertIs(core.search_page({"rows": [ok], "parse": parse, "total": 5}, 1, 3)["hasMore"], True)
        self.assertIs(core.search_page({"rows": [ok], "parse": parse, "total": 5}, 2, 3)["hasMore"], False)

    def test_styled_titles_keep_their_words(self):
        for title, shown in [("<i>Kcna3</i> and Ca<sup>2+</sup>-dependent H<sub>2</sub>O", "Kcna3 and Ca2+-dependent H2O"),
                             ("<b>Table S5</b><b>:</b><b> Array data</b>", "Table S5: Array data"),
                             ("<jats:italic>E. coli</jats:italic><jats:p>next</jats:p>", "E. coli next"),
                             ("Trust &amp;amp; care, caf&eacute;s &#8211; &LT;3", "Trust & care, cafés – <3"),
                             ("<article>a</article><aside>b</aside>", "a b"), ("a < b and c > d", "a < b and c > d"),
                             ("<scr<b>ipt>x</scr</b>ipt>y", "y"), ("&unknown; AT&T;", "&unknown; AT&T;")]:
            self.assertEqual(core.clean(title), shown)
        started = time.monotonic()
        core.clean("<a " * 200000, 300000)
        self.assertLess(time.monotonic() - started, 2)

    def test_datacite_search_sends_words_and_reads_only_what_it_needs(self):
        async def body():
            self.responses = lambda _url: reply({"data": [], "meta": {"total": 0}})
            call = self.client(title_only=False)
            await call("search", {"query": 'Coral: "reef growth" (2020)?'})
            sent = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.requests[-1]["url"]).query))
            self.assertEqual(sent["query"], 'Coral "reef growth" 2020')
            self.assertIn("client", sent["fields[dois]"].split(","))  # Proves which repository holds the record.
            self.assertNotIn("descriptions", sent["fields[dois]"])
        run(body())

    def test_wrong_account_mismatched_doi_and_hidden_data_are_not_cached(self):
        async def body():
            call = self.client()
            wrong_account, wrong_id, hidden = fixture(), fixture(), fixture()
            wrong_account["relationships"]["client"]["data"]["id"] = "other.client"
            wrong_id["attributes"]["doi"] = "10.1594/PANGAEA.23"
            hidden["attributes"]["state"] = "registered"
            self.responses = [respond({"data": x}) for x in (wrong_account, wrong_id, hidden, fixture())]
            for _ in range(3):
                self.assertIs((await call("record", {"id": ID}))["isError"], True)
            good = (await call("record", {"id": ID}))["structuredContent"]
            self.assertEqual(good["record"]["id"], ID)
            self.assertIsNone(good["record"]["authorCount"])
            self.assertIs(good["lookup"]["cacheHit"], False)
            alternate = (await call("record", {"id": "https://doi.org/" + ID.lower()}))["structuredContent"]
            self.assertIs(alternate["lookup"]["cacheHit"], True)
            self.assertEqual(len(self.requests), 4)
        run(body())

    def test_bad_comparison_and_edit_arguments_perform_zero_lookups(self):
        async def body():
            call = self.client()
            self.responses = lambda _url: RuntimeError("unexpected request")
            for action, args in [
                ("compare", {"first": ID, "second": "?"}),
                ("cite", {"id": ID, "format": None}),
                ("edit_draft", {"id": ID, "changes": {"url": "https://example.invalid"}}),
                ("edit_draft", {"id": ID, "changes": {"notes": "   Bearer example"}}),
                ("search", {"query": "authorization: example"}),
                ("search", {"query": "\u202eprivate"}),
                ("search", {"query": "\u0000"}),
                ("search", {"query": '""'}),
                ("record", {"id": ID, "refresh": "yes"}),
            ]:
                self.assertIs((await call(action, args))["isError"], True, action)
            self.assertEqual(len(self.requests), 0)
        run(body())

    def test_unexpected_hosts_methods_and_redirects_are_refused(self):
        async def body():
            self.responses = lambda _url: respond(status=302, headers={"location": "https://example.invalid"})
            origin = core.DATACITE
            for url, method in [("https://example.invalid/", "GET"), (origin + "/dois", "POST"),
                                (origin + "/dois", "PUT"), (origin + "/dois", "GET")]:
                async def record(request_json, _rid, url=url, method=method):
                    return await request_json(url, method)
                call = self.client({"normalize": lambda x: x, "record": record})
                self.assertIs((await call("record", {"id": ID}))["isError"], True)
            self.assertEqual(len(self.requests), 1)
        run(body())
        # Node checked fetch(..., {redirect: "manual"}). The Python transport keeps every status:
        # its opener's error processor returns 3xx responses instead of following them.
        self.assertTrue(any(isinstance(h, core._KeepStatus) for h in core._OPENER.handlers))

    def test_search_outage_is_not_a_bad_identifier_or_empty_result(self):
        async def body():
            self.responses = [respond(status=s, headers={"location": "https://example.invalid"}) for s in (404, 301, 404)]
            call = self.client()
            missing = await call("search", {"query": "climate"})
            self.assertIs(missing["isError"], True)
            self.assertRegex(missing["content"][0]["text"], "search is not available right now")
            self.assertRegex((await call("search", {"query": "climate"}))["content"][0]["text"], "maintenance")
            self.assertRegex((await call("record", {"id": ID}))["content"][0]["text"], "Check its identifier")
        run(body())

    def test_oversized_unreadable_and_error_responses_are_never_cached(self):
        async def body():
            call = self.client()
            self.responses = [respond(text="{}", headers={"content-length": "8000001"}), respond(text="broken JSON"),
                              respond(status=404), respond({"data": fixture()})]
            for _ in range(3):
                self.assertIs((await call("record", {"id": ID}))["isError"], True)
            self.assertEqual((await call("record", {"id": ID}))["structuredContent"]["record"]["id"], ID)
            self.assertEqual(len(self.requests), 4)
        run(body())

    def test_long_retry_after_suppresses_new_work_until_the_deadline(self):
        async def body():
            call = self.client()
            self.clock[0] = 2000000
            self.responses = [respond(status=503, headers={"retry-after": "90"}), respond({"data": fixture()})]
            self.assertIs((await call("record", {"id": ID}))["isError"], True)
            self.clock[0] += 89999
            self.assertIs((await call("record", {"id": ID, "refresh": True}))["isError"], True)
            self.assertEqual(len(self.requests), 1)
            self.clock[0] += 1
            self.assertEqual((await call("record", {"id": ID}))["structuredContent"]["record"]["id"], ID)
            self.assertEqual(len(self.requests), 2)
        run(body())

    def test_comparison_starts_both_lookups_together_and_later_requests_keep_pace(self):
        async def body():
            began = self.clock[0]

            def reply(url):
                row = fixture()
                row["id"] = row["attributes"]["doi"] = url.split("/dois/", 1)[1]
                return respond({"data": row})
            self.responses = reply
            call = self.client(interval=300)
            results = await asyncio.gather(call("compare", {"first": ID, "second": "10.1594/PANGAEA.1"}),
                                           call("record", {"id": "10.1594/PANGAEA.2"}),
                                           call("record", {"id": "10.1594/PANGAEA.3"}))
            self.assertTrue(all(not r.get("isError") for r in results))
            starts = [r["at"] - began for r in self.requests]
            self.assertEqual(len(starts), 4)
            self.assertLess(starts[1], 200, "the first pair should not wait")
            self.assertTrue(starts[2] >= 290 and starts[3] >= 590, "the sustained rate stays bounded: " + str(starts))
        run(body())

    def test_cooldown_stops_lookups_already_queued(self):
        burst = threading.Barrier(2, timeout=2)

        def limited(_url):
            # Node starts both burst requests before either reply settles. Hold the first
            # reply until its partner has started, as an instant stand-in thread may not.
            if len(self.requests) <= 2:
                burst.wait()
            return respond(status=429)

        async def sleep(seconds):
            # Queued requests wait in real time here, so they wake after the burst's replies.
            await asyncio.sleep(seconds)
            self.clock[0] += seconds * 1000
        core.sleep = sleep

        async def body():
            self.responses = limited
            call = self.client(interval=100)
            results = await asyncio.gather(*(call("record", {"id": "10.1594/PANGAEA." + str(n)}) for n in (1, 2, 3, 4)))
            self.assertTrue(all(r.get("isError") for r in results))
            self.assertEqual(len(self.requests), 2)
        run(body())


class Serve(unittest.TestCase):
    def test_slow_lookup_does_not_hold_up_other_replies_and_all_replies_are_sent(self):
        code = textwrap.dedent(f"""
            import asyncio, sys
            sys.path.insert(0, {str(CORE)!r})
            import finder_core

            async def invoke(_tool, _args):
                await asyncio.sleep(0.3)
                return {{"ok": True}}
            finder_core.serve({{"serverInfo": {{"name": "t"}}, "errorMessage": lambda _e: "x",
                               "tools": [{{"name": "slow", "inputSchema": {{}}}}], "invoke": invoke}})
        """)
        frames = "".join(json.dumps(dict({"jsonrpc": "2.0"}, **m)) + "\n" for m in (
            {"id": 1, "method": "tools/call", "params": {"name": "slow"}}, {"id": 2, "method": "ping"}))
        out = subprocess.run([sys.executable, "-I", "-B", "-c", code], input=frames, capture_output=True,
                             text=True, timeout=15, check=True).stdout
        self.assertEqual([json.loads(x)["id"] for x in out.strip().split("\n")], [2, 1])


if __name__ == "__main__":
    unittest.main()
