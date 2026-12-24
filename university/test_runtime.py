"""Offline unit tests for the university Finder runtime. No network: fetch and read are stubbed.

Ported from the earlier dataverse.test.mjs, indexes.test.mjs and google-aliases.test.mjs.
Run from the repository root: python3 -B -m unittest discover -s university -p "test_*.py"
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "university_runtime", ROOT / "plugins/finder-for-university-repositories/runtime.py")
rt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rt)

ID = "10.18130/V3/FIXTURE"
URL = "https://doi.org/" + ID
ORIGIN = "https://dataverse.lib.virginia.edu"
ARGS = {"query": "river & lakes", "limit": 1}
ITEM = {"type": "dataset", "name": "River <b>Survey</b>", "published_at": "2025-01-04", "global_id": "doi:" + ID,
        "authors": ["A. Author"], "url": ORIGIN + "/dataset.xhtml?persistentId=" + urllib.parse.quote("doi:" + ID, safe=""),
        "description": "private"}
FIELDS = [{"typeName": "title", "value": "River Survey"},
          {"typeName": "author", "value": [{"authorName": {"value": "A. Author"}}]},
          {"typeName": "datasetContact", "value": "private"}]
VERSION = {"datasetPersistentId": ITEM["global_id"], "versionState": "RELEASED", "releaseTime": "2025-01-04T14:30:00Z",
           "versionNumber": 1, "versionMinorNumber": 0, "metadataBlocks": {"citation": {"fields": FIELDS}},
           "files": [{"name": "private", "url": "https://example.invalid/?token=private"}]}


def ok(data):
    return {"status": "OK", "data": data}


def denied(_url):
    raise AssertionError("no provider request expected")


def returns(value):
    return lambda _url: value


class Raises:
    def __init__(self, case, code):
        self.case, self.code = case, code

    def __enter__(self):
        return self

    def __exit__(self, kind, error, _tb):
        self.case.assertIsInstance(error, rt.Fail, "expected " + self.code)
        self.case.assertEqual(error.code, self.code)
        return True


class Dataverse(unittest.TestCase):
    def fails(self, code):
        return Raises(self, code)

    def search(self, changes):
        return rt.dataverse("uva", dict(ARGS), returns(ok({"items": [dict(ITEM, **changes)]})), {})

    def lookup(self, changes):
        return rt.dataverse("uva", {"id": ID}, returns(ok(dict(VERSION, **changes))), {})

    def test_keyword_to_exact_release_uses_two_fixed_routes(self):
        requests = []

        def read(path):
            requests.append(path)
            return ok({"items": [ITEM]}) if len(requests) == 1 else ok(VERSION)
        [hit] = rt.dataverse("uva", dict(ARGS), read, {})
        self.assertEqual(hit, {"id": ID, "title": "River Survey", "url": URL, "authors": ["A. Author"], "authorCount": 1,
                               "date": "2025-01-04"})
        records = rt.dataverse("uva", {"id": hit["id"]}, read, {})
        self.assertEqual(records, [dict(hit, version="1.0", date=VERSION["releaseTime"])])
        self.assertEqual(requests, [
            ORIGIN + "/api/search?q=river+lakes&type=dataset&fq=publicationStatus%3APublished&per_page=1",
            ORIGIN + "/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18130%2FV3%2FFIXTURE&excludeFiles=true"])

    def test_a_pasted_title_is_searched_as_words(self):
        for typed, words in [("COVID-19: impact (2020)?", "COVID-19 impact 2020"), ('"river survey" AND lakes', '"river survey" lakes'),
                             ('open "quote', "open quote"), ("a/b -c – d", "a b c d"), ("Вода: анализ", "Вода анализ")]:
            sent = []
            rt.dataverse("uva", {"query": typed, "limit": 1}, lambda url: sent.append(url) or ok({"items": []}), {})
            self.assertEqual(urllib.parse.parse_qs(urllib.parse.urlsplit(sent[0]).query)["q"], [words])

    def test_styled_titles_keep_their_words(self):
        for title, shown in [("<i>Kcna3</i> and Ca<sup>2+</sup>-dependent H<sub>2</sub>O", "Kcna3 and Ca2+-dependent H2O"),
                             ("Trust &amp; care: caf&eacute;s &#8211; a study", "Trust & care: cafés – a study"),
                             ("One<br/>two", "One two"), ("a &lt; b", "a < b")]:
            self.assertEqual(rt.clean(title), shown)
        self.assertEqual(rt.clean("Mail a&#64;b.example"), "", "an encoded address stays private")

    def test_messages_follow_the_language_and_records_do_not(self):
        for sentence in [*rt.FAILURE.values(), "Published dataset metadata", "OpenAlex, partial index"]:
            self.assertEqual(len(rt.TEXT[sentence]), 5)
        saved = rt.READ.read
        self.addCleanup(setattr, rt.READ, "read", saved)
        rt.READ.read = lambda *_: ok({"items": [ITEM, dict(ITEM, published_at=None)]})
        source = next(r["id"] for r in rt.ROWS if r.get("route") == "Dataverse")

        def ask(**args):
            return rt.dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                "params": {"name": "university_search", "arguments": dict(args, source=source)}})["result"]
        plain = ask(query="river")["structuredContent"]
        self.assertNotIn("language", plain)
        for language in rt.LANGUAGES[1:]:
            with self.subTest(language=language):
                found = ask(query="river", language=language)["structuredContent"]
                self.assertEqual((found["language"], found["direction"]), (language, "rtl" if language == "ar" else "ltr"))
                self.assertEqual((found["records"], found["omittedCount"]), (plain["records"], 1))
                self.assertFalse({found["coverage"], *found["warnings"]} & {plain["coverage"], *plain["warnings"]})
                refused = ask(query="token=private", language=language)
                self.assertEqual(refused["content"][0]["text"], rt.say(rt.FAILURE["invalid"], language))
        self.assertTrue(ask(query="river", language="de")["isError"])

    def test_only_uva_and_invalid_inputs_never_reach_a_provider(self):
        for key in ["pku", "harvard", "UVA", ORIGIN, "__proto__", ["uva"]]:
            with self.fails("invalid"):
                rt.dataverse(key, dict(ARGS), denied, {})
        cases = [None, [], {}, {"id": ID, "limit": 1}, dict(ARGS, page=2), dict(ARGS, id=ID),
                 {"id": "10.18170/DVN/TEST"}, {"id": "10.18130/../BAD"}, {"id": URL + "?token=x"}, {"id": "doi:doi:" + ID}]
        cases += [dict(ARGS, limit=limit) for limit in [0, 4, 1.5, True, "2"]]
        cases += [dict(ARGS, query=q) for q in ["*", "", "x" * 121, "x\n", "name@example.org", "https://example.org",
                                                 "token=private", "10.7910/DVN/TEST"]]
        for invalid in cases:
            with self.subTest(args=invalid), self.fails("invalid"):
                rt.dataverse("uva", invalid, denied, {})

    def test_search_rejects_wrong_provider_malformed_records_and_conflicts(self):
        for bad in [{"type": "file"}, {"name": " <b></b> "}, {"global_id": "doi:10.7910/DVN/OTHER"},
                    {"global_id": "doi:10.18130/V3/../OTHER"}, {"url": "https://other.invalid/" + ID},
                    {"url": URL + "?token=x"}, {"url": ITEM["url"] + "&x=1"}, {"url": URL + "DIFFERENT"},
                    {"authors": [{}]}, {"name": "https://example.invalid/?token=x"}, {"published_at": "unknown"}]:
            with self.subTest(bad=bad), self.fails("schema"):
                self.search(bad)
        for changes in [{"published_at": None}, {"versionState": "DRAFT"}, {"version_state": "DEACCESSIONED"}]:
            with self.subTest(changes=changes), self.fails("unavailable"):
                self.search(changes)
        for malformed in [None, {}, ok(None), ok({"items": [None]}), ok({"items": [ITEM, ITEM]})]:
            with self.subTest(response=malformed), self.fails("schema"):
                rt.dataverse("uva", dict(ARGS), returns(malformed), {})
        with self.fails("schema"):
            rt.dataverse("uva", dict(ARGS, limit=2), returns(ok({"items": [ITEM, ITEM]})), {})
        self.assertEqual(rt.dataverse("uva", dict(ARGS), returns(ok({"items": []})), {}), [])

    def test_exact_release_requires_matching_doi_version_and_one_title(self):
        for changes in [{"datasetPersistentId": "doi:10.18130/V3/OTHER"}, {"datasetPersistentURL": URL + "?token=x"},
                        {"versionNumber": 0}, {"versionNumber": "1"}, {"versionMinorNumber": -1}, {"versionMinorNumber": 0.1},
                        {"versionNumber": True}, {"versionNumber": 2 ** 53}, {"metadataBlocks": None},
                        {"metadataBlocks": {"citation": {"fields": [FIELDS[0], FIELDS[0]]}}}]:
            with self.subTest(changes=changes), self.fails("schema"):
                self.lookup(changes)
        with self.fails("unavailable"):
            self.lookup({"versionState": "DRAFT"})
        for given in [URL, "doi:" + ID.lower()]:
            [record] = rt.dataverse("uva", {"id": given}, returns(ok(VERSION)), {})
            self.assertEqual(record["id"], ID)

    def test_provider_errors_propagate_once(self):
        calls = []
        busy = rt.Fail("busy")

        def read(_url):
            calls.append(1)
            raise busy
        with self.assertRaises(rt.Fail) as raised:
            rt.dataverse("uva", dict(ARGS), read, {})
        self.assertIs(raised.exception, busy)
        self.assertEqual(len(calls), 1)
        with self.fails("unavailable"):
            rt.dataverse("uva", {"id": ID}, returns({"status": "ERROR", "message": "private"}), {})

    def test_one_restricted_row_cannot_hide_a_verified_dataset(self):
        page = {}
        records = rt.dataverse("uva", dict(ARGS, limit=2), returns(ok({"items": [dict(ITEM, versionState="DRAFT"), ITEM]})), page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], ID)
        self.assertEqual(page["omittedCount"], 1)
        self.assertEqual(len(page["warnings"]), 1)
        with self.fails("schema"):
            self.search({"published_at": "2025-02-29"})
        with self.fails("schema"):
            self.search({"name": "access_token=example"})
        [long] = self.search({"authors": ["Author %d" % i for i in range(16)]})
        self.assertEqual(long["authorCount"], 16)
        self.assertEqual(len(long["authors"]), 12)

    def test_release_dates_follow_javascript_date_parsing(self):
        for date, valid in [("2024-01-01T10:00", True), ("2024-01-01T10", False), ("2024-01-01T24:00:00.000", True),
                            ("2024-01-01T24:00:01", False), ("2024-01-01T10:00:00+0500", True), ("2024-01-01T10:00:00+05", False),
                            ("2024-01-01T10:00+24:00", False), ("2023-02-30", False), ("2024-02-29", True),
                            ("2024-01-01T10:00:00.1234567Z", True), ("2024-01-01T10:00:00-05:00Z", False)]:
            with self.subTest(date=date):
                if valid:
                    self.assertEqual(self.lookup({"releaseTime": date})[0]["date"], date)
                else:
                    with self.fails("schema"):
                        self.lookup({"releaseTime": date})


ALEX = {"route": "OpenAlex", "id": "S123"}
AIRE = {"route": "OpenAIRE", "id": "opendoar____::abc"}
INDEX_ARGS = {"query": "river & soil", "limit": 1}
LOCATION = {"source": {"id": "https://openalex.org/S123", "type": "repository"}, "landing_page_url": "http://hdl.handle.net/2433/123"}
HIT = {"id": "https://openalex.org/W10", "display_name": "<b>River</b>", "locations": [LOCATION]}
PRODUCT = {"id": "doi_________::abc", "mainTitle": "River", "instances": [{"hostedBy": {"key": AIRE["id"]}}]}


class Indexes(unittest.TestCase):
    def fails(self, code):
        return Raises(self, code)

    def test_openalex_filters_on_location_and_verifies_the_same_id(self):
        def read(link):
            u = urllib.parse.urlsplit(link)
            params = dict(urllib.parse.parse_qsl(u.query))
            self.assertEqual(u.scheme + "://" + u.netloc, "https://api.openalex.org")
            self.assertEqual(params["filter"], "locations.source.id:S123")
            self.assertEqual(params["search"], INDEX_ARGS["query"])
            return {"results": [HIT]}
        [match] = rt.indexed(ALEX, dict(INDEX_ARGS), read, {})
        self.assertEqual(match["resolver"], "https://hdl.handle.net/2433/123")
        self.assertEqual(match["title"], "River")
        self.assertEqual(rt.indexed(ALEX, {"id": match["id"]}, returns(HIT), {}), [match])
        with self.fails("schema"):
            rt.indexed(ALEX, {"id": "W11"}, returns(HIT), {})
        with self.fails("schema"):
            rt.indexed(dict(ALEX, id="S124"), {"id": match["id"]}, returns(HIT), {})
        self.assertEqual(rt.indexed(ALEX, dict(INDEX_ARGS), returns({"results": []}), {}), [])

    def test_ignore_unrelated_locations_signed_links_and_malformed_ids(self):
        for landing in ["https://example.com/file.pdf", "https://doi.org/10.1234/test?token=foo",
                        "https://hdl.handle.net/1234/../private", "https://doi.org@invalid.com/10.1234/abc"]:
            data = dict(HIT, locations=[dict(LOCATION, landing_page_url=landing),
                                        dict(LOCATION, source={"id": "https://openalex.org/S222", "type": "repository"})])
            [r] = rt.indexed(ALEX, {"id": "W10"}, returns(data), {})
            self.assertIsNone(r["resolver"])
        for rid in ["W1#test", "../../", "S123", None]:
            with self.fails("invalid"):
                rt.indexed(ALEX, {"id": rid}, denied, {})
        for results in [None, [HIT, HIT], [dict(HIT, display_name="")],
                        [dict(HIT, locations=[{"source": dict(LOCATION["source"], type="journal")}])]]:
            with self.subTest(results=results), self.fails("schema"):
                rt.indexed(ALEX, dict(INDEX_ARGS), returns({"results": results}), {})

    def test_openaire_hosted_by_is_mandatory(self):
        def read(link):
            params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(link).query))
            self.assertEqual(params["filter"], "instances.hostedBy.key:" + AIRE["id"])
            return {"results": [PRODUCT]}
        [r] = rt.indexed(AIRE, dict(INDEX_ARGS), read, {})
        self.assertEqual(r["id"], PRODUCT["id"])
        with self.fails("schema"):
            rt.indexed(AIRE, {"id": r["id"]}, returns({"results": [dict(PRODUCT, instances=[])]}), {})

    def test_openaire_finds_one_record_with_a_filter(self):
        rid = PRODUCT["id"]

        def read(link):
            u = urllib.parse.urlsplit(link)
            params = dict(urllib.parse.parse_qsl(u.query))
            self.assertEqual(u.path, "/graph/v4/research-products")
            self.assertEqual((params["filter"], params["page_size"]), ("id:" + rid, "1"))
            return {"results": [PRODUCT]}
        [r] = rt.indexed(AIRE, {"id": rid}, read, {})
        self.assertEqual(rt.indexed(AIRE, dict(INDEX_ARGS), returns({"results": [PRODUCT]}), {}), [r])
        self.assertEqual(r["url"], "https://api.openaire.eu/graph/v4/research-products?filter=id:" + rid)
        with self.fails("unavailable"):
            rt.indexed(AIRE, {"id": rid}, returns({"results": []}), {})
        with self.fails("schema"):
            rt.indexed(AIRE, {"id": "other::wrong"}, returns({"results": [PRODUCT]}), {})
        for answer in [PRODUCT, {"results": [PRODUCT, PRODUCT]}, None]:
            with self.subTest(answer=answer), self.fails("schema"):
                rt.indexed(AIRE, {"id": rid}, returns(answer), {})
        with self.fails("invalid"):
            rt.indexed(AIRE, {"id": "https://evil.invalid/"}, denied, {})

    def test_mixed_pages_keep_checked_records(self):
        for provider, row, bad in [(ALEX, HIT, dict(HIT, locations=[])), (AIRE, PRODUCT, dict(PRODUCT, instances=[]))]:
            page = {}
            records = rt.indexed(provider, dict(INDEX_ARGS, limit=2), returns({"results": [bad, row]}), page)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["title"], "River")
            self.assertIsNone(records[0]["authorCount"])
            self.assertEqual(page["omittedCount"], 1)
            self.assertEqual(len(page["warnings"]), 1)
            with self.fails("schema"):
                rt.indexed(provider, dict(INDEX_ARGS, limit=2), returns({"results": [bad, bad]}), {})

    def test_malformed_or_mixed_requests_never_call_the_index(self):
        for query in ["private@example.org", "  Bearer test", "refresh_token=sample", "view_only:sample", "client_secret=sample",
                      "api-key=sample", "https://example.invalid/", "X-Amz-Signature=sample", "x\n", "", "x" * 121]:
            with self.subTest(query=query), self.fails("invalid"):
                rt.indexed(ALEX, {"query": query, "limit": 1}, denied, {})
        for malformed in [dict(INDEX_ARGS, id="W10"), dict(INDEX_ARGS, limit=0), dict(INDEX_ARGS, limit=4), None, []]:
            with self.subTest(args=malformed), self.fails("invalid"):
                rt.indexed(AIRE, malformed, denied, {})

    def test_returned_metadata_is_sanitized(self):
        with self.fails("schema"):
            rt.indexed(ALEX, {"id": "W10"}, returns(dict(HIT, display_name="view_only=sample")), {})
        [safe] = rt.indexed(ALEX, {"id": "W10"}, returns(dict(HIT, authorships=[
            {"author": {"display_name": "A Author"}}, {"author": {"display_name": "client_secret=sample"}}])), {})
        self.assertEqual(safe["authorCount"], 2)
        self.assertEqual(safe["authors"], ["A Author"])
        self.assertNotIn("sample", rt.to_json(safe))

    def test_datacite_needs_the_account_and_its_host(self):
        source = "gdcc.jhu"
        row = {"id": "10.7281/t1/abc", "relationships": {"client": {"data": {"id": "gdcc.jhu"}}},
               "attributes": {"state": "findable", "titles": [{"title": "River"}], "creators": [{"name": "Lee, A"}],
                              "publicationYear": 2020, "url": "https://archive.data.jhu.edu/x"}}

        def read(link):
            params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(link).query))
            self.assertEqual(params["client-id"], "gdcc.jhu")
            self.assertEqual(params["query"], "river AND or AND client")
            return {"data": [row]}
        [r] = rt.datacite(source, {"query": "river) OR client:*", "limit": 1}, read, {})
        self.assertEqual(r, {"id": row["id"], "title": "River", "authors": ["Lee, A"], "authorCount": 1, "date": "2020",
                             "url": "https://doi.org/10.7281/t1/abc", "resolver": "https://doi.org/10.7281/t1/abc"})
        self.assertEqual(rt.datacite(source, {"id": r["id"]}, returns({"data": row}), {}), [r])
        other = dict(row, relationships={"client": {"data": {"id": "kmot.rdr"}}})
        elsewhere = dict(row, attributes=dict(row["attributes"], url="https://other.example/archive.data.jhu.edu"))
        draft = dict(row, attributes=dict(row["attributes"], state="registered"))
        for data in [other, elsewhere, draft, dict(row, id="10.7281/other"), None]:
            with self.subTest(data=data), self.fails("schema"):
                rt.datacite(source, {"id": r["id"]}, returns({"data": data}), {})
        with self.fails("invalid"):
            rt.datacite("cern.zenodo", {"id": r["id"]}, denied, {})
        for rid in ["W1", "10.7281/../x", "10.7281/a?b", ""]:
            with self.fails("invalid"):
                rt.datacite(source, {"id": rid}, denied, {})

    def test_landing_page_hosts_follow_the_url_standard(self):
        host = "archive.data.jhu.edu"
        for link, expected in [("https://ARCHIVE.data.jhu.edu:443/x", host), ("https:archive.data.jhu.edu/x", host),
                               ("https://user:pw@archive.data.jhu.edu/x", host), (" \thttps://archive%2Edata.jhu.edu/x", host),
                               ("https://archive.data.jhu.edu\\x", host), ("ftp://archive.data.jhu.edu", host),
                               ("foo://archive.data.jhu.edu", host), ("https://archive.data.jhu.edu.evil.example/", "archive.data.jhu.edu.evil.example"),
                               ("https://archive.data.jhu.edu:99999/", None), ("https://", None), ("archive.data.jhu.edu", None),
                               ("https://archive%2Fdata.jhu.edu/", None), ("https://１２７.0.0.1/", None)]:
            with self.subTest(link=link):
                self.assertEqual(rt.hostname(link), expected)


class Transport(unittest.TestCase):
    def setUp(self):
        self.real = rt.fetch, rt.now_ms, rt.sleep
        self.clock = [1_000_000]
        rt.now_ms = lambda: self.clock[0]
        rt.sleep = lambda ms: self.clock.__setitem__(0, self.clock[0] + ms)

    def tearDown(self):
        rt.fetch, rt.now_ms, rt.sleep = self.real

    def fails(self, code):
        return Raises(self, code)

    def test_fixed_origins_bounded_payload_and_cooldown(self):
        url = "https://api.openalex.org/works/W1"
        calls = []

        def fetch(href, _deadline, headers=None):
            calls.append(href)
            self.assertEqual(href, url)
            self.assertNotIn("Authorization", headers)
            return rt.Response(429, {"retry-after": "7200"})
        rt.fetch = fetch
        read = rt.Transport().read
        for unsafe in ["https://other.invalid/works/W1", "https://me@api.openalex.org/works/W1", url + "#bad",
                       url.replace("/works", "/sources")]:
            with self.fails("invalid"):
                read("OpenAlex", unsafe)
        for _ in range(2):
            with self.fails("busy"):
                read("OpenAlex", url)
        self.assertEqual(len(calls), 1)
        for status, body, code in [(302, b"", "redirect"), (403, b"", "unavailable"), (200, b"bad", "schema"),
                                   (200, b" " * 4194305, "size")]:
            rt.fetch = lambda *_a, status=status, body=body, **_k: rt.Response(status, {"content-type": "application/json"}, [body])
            with self.fails(code):
                rt.Transport().read("OpenAlex", url)
        rt.fetch = lambda *_a, **_k: rt.Response(200, {"content-type": "application/json"}, [json.dumps(HIT).encode()])
        self.assertEqual(rt.Transport().read("OpenAlex", url), HIT)

    def test_rejected_response_streams_are_closed_before_use(self):
        for status, headers, code in [(302, {}, "redirect"), (503, {}, "busy"),
                                      (200, {"content-type": "application/json-other"}, "schema"),
                                      (200, {"content-type": "application/json", "content-length": "4200000"}, "size")]:
            closed = []
            rt.fetch = (lambda *_a, status=status, given=headers, **_k:
                        rt.Response(status, given, iter(()), lambda: closed.append(1)))
            with self.subTest(status=status, headers=headers), self.fails(code):
                rt.Transport().read("OpenAlex", "https://api.openalex.org/works/W10")
            self.assertTrue(closed)


class Aliases(unittest.TestCase):
    def test_antigravity_compact_tools_keep_canonical_schemas_and_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "build"
            subprocess.run([sys.executable, "-B", str(ROOT / "university/build.py"), "--output", str(out),
                            "--source", "S7407051236"], check=True, capture_output=True, timeout=30)
            slug = "finder-for-eth-zurich-research-collection"
            cwd = out / "plugins" / slug

            def run(flag, names):
                requests = [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": names[0], "arguments": {}}},
                            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                             "params": {"name": "other_research_search", "arguments": {"query": "test"}}}]
                p = subprocess.run([sys.executable, "-I", "-B", "runtime.py", *flag], cwd=cwd, check=True, timeout=15,
                                   input="".join(json.dumps(r) + "\n" for r in requests), text=True, capture_output=True)
                listing, invalid, unknown = map(json.loads, p.stdout.splitlines())
                self.assertEqual([t["name"] for t in listing["result"]["tools"]], names)
                self.assertIs(invalid["result"]["isError"], True)
                self.assertEqual(unknown["error"]["code"], -32602)
                return listing["result"]["tools"]
            original = run([], ["eth_zurich_research_collection_search", "eth_zurich_research_collection_record"])
            compact = run(["--antigravity-tool-aliases"], ["repo_search", "repo_record"])

            def shape(tools):
                return [{k: v for k, v in t.items() if k != "name"} for t in tools]
            self.assertEqual(shape(original), shape(compact))
            self.assertTrue(all(len("mcp_" + slug + "_r_" + t["name"]) <= 64 for t in compact))
            self.assertTrue(all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in original))


if __name__ == "__main__":
    unittest.main()
