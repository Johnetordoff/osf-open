"""Offline tests for finder.py: the federal science and repository-specific profiles.

Ported from finder.test.mjs, next-profiles.test.mjs and review-candidates.test.mjs.
No network: every test supplies its own fetcher, clock and sleep.
"""
import asyncio
import email.utils
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
import urllib.parse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import finder  # noqa: E402

ROWS = {
    "earthdata": {"id": "C1000000001-TEST", "title": "Synthetic collection", "version_id": "001", "data_center": "TEST",
                  "summary": "Synthetic metadata"},
    "sciencebase": {"id": "0123456789abcdef01234567", "title": "Synthetic data release", "summary": "Synthetic metadata"},
    "osti": {"osti_id": "1234567", "title": "Synthetic report", "doi": "https://doi.org/10.9999/test",
             "authors": ["Synthetic Author"], "description": "Synthetic metadata"},
}


def ident(key, row):
    return row.get("id") or row.get("osti_id")


def wrap(key, row, many):
    if key == "earthdata":
        return {"feed": {"entry": [row]}}
    if key == "sciencebase":
        return {"items": [row]} if many else row
    return [row]


def page_of(key, items):
    return {"feed": {"entry": items}} if key == "earthdata" else {"items": items} if key == "sciencebase" else items


def reply(data, status=200, headers=None):
    return finder.Response(status, headers or {}, [json.dumps(data).encode()])


def run(coro):
    return asyncio.run(coro)


class Kit:
    """A Finder with a scripted fetcher and a clock that only moves when told."""

    def __init__(self, key, responses, start=100, sleep=None):
        self.ms, self.calls, self.responses = start, [], list(responses)
        self.app = finder.Finder(key, fetcher=self.fetch, now=lambda: self.ms, sleep=sleep)

    def fetch(self, url, deadline, method="GET", body=None, headers=None):
        self.calls.append({"url": urllib.parse.urlsplit(url), "method": method, "headers": headers, "deadline": deadline})
        if not self.responses:
            raise AssertionError("unexpected request")
        r = self.responses.pop(0)
        return r if isinstance(r, finder.Response) else reply(r)

    def advance(self, n=1200):
        self.ms += n

    def call(self, name, args):
        return run(self.app.call(name, args))


def origin(u):
    return u.scheme + "://" + u.netloc


def params(u):
    return {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}


class FederalProfiles(unittest.TestCase):
    def test_search_and_exact_record_without_redirects_or_writes(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                kit = Kit(key, [wrap(key, row, True), wrap(key, row, False)])
                s = kit.call(key + "_search", {"query": "coastal & sediment", "limit": 5, "page": 2})
                self.assertEqual(s["structuredContent"]["records"][0]["id"], ident(key, row))
                self.assertEqual(s["structuredContent"]["records"][0]["title"], row["title"])
                self.assertIsNone(s["structuredContent"]["nextPage"])
                kit.advance()
                exact = kit.call(key + "_record", {"id": ident(key, row)})
                self.assertEqual(exact["structuredContent"]["record"]["id"], ident(key, row))
                self.assertIsNone(exact["structuredContent"]["record"]["license"])
                for c in kit.calls:
                    self.assertEqual(origin(c["url"]), finder.PROFILES[key]["origin"])
                    self.assertEqual(c["method"], "GET")
                first = params(kit.calls[0]["url"])
                self.assertEqual(first["keyword" if key == "earthdata" else "q"], "coastal & sediment")
                self.assertEqual(first["offset" if key == "sciencebase" else "page_num" if key == "earthdata" else "page"],
                                 "5" if key == "sciencebase" else "2")

    def test_invalid_ids_private_queries_and_extra_fields_send_nothing(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                kit, rid = Kit(key, []), ident(key, row)
                for args in ({"id": "https://example.org/private"}, {"id": rid + "/../secret"}, {"id": rid, "token": "secret"}):
                    self.assertTrue(kit.call(key + "_record", args)["isError"])
                for args in ({"query": "token=secret"}, {"query": "foo", "limit": 1}, {"query": "foo", "page": 26},
                             {"query": "https://example.org"}, {"query": "foo", "extra": "bad"}):
                    self.assertTrue(kit.call(key + "_search", args)["isError"])
                self.assertEqual(kit.calls, [])

    def test_mismatched_id_and_malformed_search_then_recovery(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                wrong = (dict(row, id="C1000000002-TEST") if key == "earthdata" else
                         dict(row, id="1123456789abcdef01234567") if key == "sciencebase" else dict(row, osti_id="1234568"))
                kit, rid = Kit(key, [wrap(key, wrong, False), {}, wrap(key, row, False)]), ident(key, row)
                self.assertTrue(kit.call(key + "_record", {"id": rid})["isError"])
                kit.advance()
                self.assertTrue(kit.call(key + "_search", {"query": "test"})["isError"])
                kit.advance()
                self.assertEqual(kit.call(key + "_record", {"id": rid})["structuredContent"]["record"]["id"], rid)

    def test_retry_after_stops_requests_until_the_cooldown_ends(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                rid = ident(key, row)
                kit = Kit(key, [finder.Response(429, {"retry-after": "7200"}), wrap(key, row, False)])
                self.assertTrue(kit.call(key + "_record", {"id": rid})["isError"])
                kit.advance(3_600_001)
                self.assertTrue(kit.call(key + "_record", {"id": rid})["isError"])
                self.assertEqual(len(kit.calls), 1)
                kit.advance(3_600_000)
                self.assertEqual(kit.call(key + "_record", {"id": rid})["structuredContent"]["record"]["id"], rid)
                self.assertEqual(len(kit.calls), 2)

    def test_exact_lookup_rejects_redirect_forbidden_and_oversized(self):
        for key, row in ROWS.items():
            for response in (finder.Response(302, {"location": "https://example.org"}), finder.Response(403, {}),
                             finder.Response(200, {"content-length": "4000001"}, [b"{}"])):
                with self.subTest(key=key, status=response.status):
                    kit = Kit(key, [response])
                    self.assertTrue(kit.call(key + "_record", {"id": ident(key, row)})["isError"])
                    self.assertEqual(len(kit.calls), 1)

    def test_stdio_executable_exposes_only_source_tools(self):
        for key in ROWS:
            with self.subTest(key=key):
                messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "unknown", "arguments": {}}}]
                proc = subprocess.run([sys.executable, "-I", "-B", str(HERE / "finder.py"), key], timeout=10,
                                      input="\n".join(map(json.dumps, messages)) + "\n", capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                result = [json.loads(line) for line in proc.stdout.strip().split("\n")]
                self.assertEqual([t["name"] for t in result[1]["result"]["tools"]], [key + "_search", key + "_record"])
                self.assertEqual(result[2]["error"]["code"], -32602)

    def test_unknown_provider_cannot_be_launched(self):
        with self.assertRaises(finder.FinderError) as caught:
            finder.Finder("__proto__")
        self.assertEqual(caught.exception.code, "invalid")

    def test_osti_doi_author_normalization_and_canonical_link(self):
        kit = Kit("osti", [[ROWS["osti"]]])
        r = kit.call("osti_record", {"id": "1234567"})["structuredContent"]["record"]
        self.assertEqual(r["doi"], "10.9999/test")
        self.assertEqual(r["url"], "https://www.osti.gov/biblio/1234567")
        self.assertEqual(r["authors"], ["Synthetic Author"])

    def test_search_then_exact_lookup_waits_without_a_false_429(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                clock, requests, waits = [500], [], []

                async def sleep(ms):
                    waits.append(ms)
                    clock[0] += ms

                def fetch(*_):
                    requests.append(clock[0])
                    return reply(wrap(key, row, len(requests) == 1))
                app = finder.Finder(key, fetcher=fetch, now=lambda: clock[0], sleep=sleep)
                found = run(app.call(key + "_search", {"query": "public test"}))
                exact = run(app.call(key + "_record", {"id": found["structuredContent"]["records"][0]["id"]}))
                self.assertEqual(exact["structuredContent"]["record"]["id"], ident(key, row))
                self.assertEqual(requests, [500, 1600])
                self.assertEqual(waits, [1100])

    def test_a_timer_waking_early_keeps_pacing_without_a_queue_error(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                clock, requests, waits = [500], [], []

                async def sleep(ms):
                    waits.append(ms)
                    clock[0] += ms - 1

                def fetch(*_):
                    requests.append(clock[0])
                    return reply(wrap(key, row, len(requests) == 1))
                app = finder.Finder(key, fetcher=fetch, now=lambda: clock[0], sleep=sleep)
                run(app.call(key + "_search", {"query": "coastal"}))
                exact = run(app.call(key + "_record", {"id": ident(key, row)}))
                self.assertEqual(exact["structuredContent"]["record"]["id"], ident(key, row))
                self.assertEqual(requests, [500, 1600])
                self.assertEqual(waits, [1100, 2])

    def test_queued_calls_are_rechecked_after_a_throttle_with_an_http_date(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                clock, calls = [1767225600000], [0]  # 2026-01-01T00:00:00Z
                until = email.utils.formatdate((clock[0] + 7_200_000) / 1000, usegmt=True)

                async def sleep(ms):
                    clock[0] += ms

                def fetch(*_):
                    calls[0] += 1
                    return finder.Response(503, {"retry-after": until}) if calls[0] == 1 else reply(wrap(key, row, False))
                app = finder.Finder(key, fetcher=fetch, now=lambda: clock[0], sleep=sleep)

                async def both():
                    return await asyncio.gather(app.call(key + "_search", {"query": "public test"}),
                                                app.call(key + "_record", {"id": ident(key, row)}))
                results = run(both())
                self.assertTrue(all(r["isError"] and "7200 seconds" in r["content"][0]["text"] for r in results))
                self.assertEqual(calls[0], 1)
                clock[0] += 7_200_000
                self.assertEqual(run(app.call(key + "_record", {"id": ident(key, row)}))["structuredContent"]["record"]["id"],
                                 ident(key, row))
                self.assertEqual(calls[0], 2)

    def test_invalid_private_and_duplicate_rows_keep_the_next_page(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                items = [None, dict(row, title="Should never return", visibility="private"), row, row, {}]
                found = Kit(key, [page_of(key, items)]).call(key + "_search", {"query": "sediment"})
                data = found["structuredContent"]
                self.assertEqual((data["count"], data["omittedCount"], len(data["warnings"]), data["nextPage"]), (1, 4, 1, 2))
                self.assertEqual(data["records"][0]["id"], ident(key, row))
                self.assertNotIn("Should never return", found["content"][0]["text"])

    def test_messages_follow_the_language_and_records_do_not(self):
        for key, row in ROWS.items():
            kit = Kit(key, [page_of(key, [None, row]), wrap(key, row, False)] * len(finder.LANGUAGES))
            plain = kit.call(key + "_search", {"query": "sediment"})["structuredContent"]
            kit.advance()
            exact = kit.call(key + "_record", {"id": ident(key, row)})["structuredContent"]
            self.assertNotIn("language", plain)
            for language in finder.LANGUAGES[1:]:
                with self.subTest(key=key, language=language):
                    kit.advance()
                    found = kit.call(key + "_search", {"query": "sediment", "language": language})["structuredContent"]
                    kit.advance()
                    one = kit.call(key + "_record", {"id": ident(key, row), "language": language})["structuredContent"]
                    for answer in (found, one):
                        self.assertEqual((answer["language"], answer["direction"]), (language, "rtl" if language == "ar" else "ltr"))
                    self.assertEqual(found["warnings"], [finder.say(finder.OMITTED, language, count=1)])
                    self.assertNotEqual(found["warnings"], plain["warnings"])
                    for got, english in ((found["records"][0], plain["records"][0]), (one["record"], exact["record"])):
                        self.assertNotEqual(got["access"], english["access"])
                        self.assertEqual(dict(got, access=None), dict(english, access=None))
                    refused = kit.call(key + "_search", {"query": "https://example.org", "language": language})
                    self.assertEqual(refused["content"][0]["text"], finder.say(finder.ERROR_TEXT["invalid"], language))

    def test_an_unknown_language_is_refused_before_any_request(self):
        for value in ("de", "", None, 5, ["fr"]):
            with self.subTest(value=value):
                refused = Kit("osti", []).call("osti_search", {"query": "test", "language": value})
                self.assertEqual(refused["content"][0]["text"], finder.ERROR_TEXT["invalid"])

    def test_every_sentence_has_every_language_and_the_same_values(self):
        self.assertLessEqual({*finder.ERROR_TEXT.values(), finder.WAIT, finder.OMITTED, finder.SKIPPED}, set(finder.TEXT))
        for english, lines in finder.TEXT.items():
            with self.subTest(text=english):
                self.assertEqual(len(lines), len(finder.LANGUAGES) - 1)
                for line in lines:
                    self.assertEqual(line.count("{count}"), english.count("{count}"))

    def test_no_matches_all_invalid_pages_and_private_exact_records_differ(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                kit = Kit(key, [page_of(key, []), page_of(key, [{}, None]), wrap(key, dict(row, public=False), False)])
                empty = kit.call(key + "_search", {"query": "test"})
                self.assertEqual(empty["structuredContent"]["count"], 0)
                self.assertIsNone(empty["structuredContent"]["nextPage"])
                kit.advance()
                self.assertTrue(kit.call(key + "_search", {"query": "test"})["isError"])
                kit.advance()
                self.assertTrue(kit.call(key + "_record", {"id": ident(key, row)})["isError"])

    def test_credential_patterns_are_refused_before_any_request(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                kit = Kit(key, [page_of(key, [row])])
                for query in ("  Bearer example", "foo view_only = example", "signature=example", "client_secret: example",
                              "authorization: example", "example@example.org", "public\u202equery"):
                    result = kit.call(key + "_search", {"query": query})
                    self.assertTrue(result["isError"])
                    self.assertNotIn(query, result["content"][0]["text"])
                self.assertEqual(kit.calls, [])
                self.assertEqual(kit.call(key + "_search", {"query": "token frequency"})["structuredContent"]["count"], 1)
                self.assertEqual(len(kit.calls), 1)

    def test_a_chunked_oversize_body_is_refused_and_closed(self):
        for key, row in ROWS.items():
            with self.subTest(key=key):
                closed = []
                body = finder.Response(200, {}, iter([bytes(4_000_001)]), lambda: closed.append(True))
                kit = Kit(key, [body, wrap(key, row, False)])
                bad = kit.call(key + "_record", {"id": ident(key, row)})
                self.assertTrue(bad["isError"])
                self.assertIn("size limit", bad["content"][0]["text"])
                self.assertTrue(closed)
                kit.advance()
                self.assertEqual(kit.call(key + "_record", {"id": ident(key, row)})["structuredContent"]["record"]["id"],
                                 ident(key, row))

    def test_osti_never_truncates_a_doi_and_reports_partial_authors(self):
        base = ROWS["osti"]
        kit = Kit("osti", [[dict(base, doi="10.9999/test" + "a" * 300, authors=None)],
                           [dict(base, doi="doi:10.9999/test", authors=["Example Author"] * 32)],
                           [dict(base, doi="10.9999/../test", authors=[])]])

        def get():
            return kit.call("osti_record", {"id": base["osti_id"]})["structuredContent"]["record"]
        first = get()
        self.assertEqual((first["doi"], first["authorCount"], first["authorsPartial"]), (None, None, None))
        kit.advance()
        second = get()
        self.assertEqual((second["doi"], second["authorCount"], len(second["authors"]), second["authorsPartial"]),
                         ("10.9999/test", 32, 30, True))
        kit.advance()
        last = get()
        self.assertEqual((last["doi"], last["authorCount"], last["authorsPartial"]), (None, 0, False))

    def test_scripts_and_credential_shaped_metadata_are_omitted(self):
        record = finder.PROFILES["earthdata"]["map"](dict(ROWS["earthdata"], title="<script>hidden</script> Ocean &amp; ice",
                                                          summary="https://example.invalid/?signature=example"))
        self.assertEqual(record["title"], "Ocean & ice")
        self.assertIsNone(record["summary"])
        usgs = finder.PROFILES["sciencebase"]["map"](dict(ROWS["sciencebase"], summary="<style>hidden</style>", body="Visible text"))
        self.assertEqual(usgs["summary"], "Visible text")

    def test_slow_public_searches_have_time_to_finish(self):
        for key in ("sciencebase", "osti"):
            kit = Kit(key, [[] if key == "osti" else {"items": []}])
            started = time.monotonic()
            self.assertNotIn("isError", kit.call(key + "_search", {"query": "coast"}))
            self.assertAlmostEqual(kit.calls[0]["deadline"] - started, 30, delta=1)


BLS_SURVEY = {"status": "REQUEST_SUCCEEDED", "Results": {"survey": [{"survey_abbreviation": "TU", "survey_name": "American Time Use"}]}}
EPA = [{"TRI_FACILITY_ID": "12345ABCDEF1234", "FACILITY_NAME": "Example Research Plant", "CITY_NAME": "Example", "STATE_ABBR": "PA"}]
NOAA = {"stations": [{"id": "9414290", "name": "San Francisco", "state": "CA"}]}
FIXTURES = {
    "epa": {"q": "Research", "id": "12345ABCDEF1234", "search": EPA, "exact": EPA},
    "noaa": {"q": "San Francisco", "id": "9414290", "search": NOAA, "exact": NOAA},
    "blm": {"q": "Cadastral", "id": "Cadastral", "search": {"folders": ["Cadastral"]},
            "exact": {"services": [{"name": "Cadastral/Example", "type": "MapServer"}]}},
    "bls": {"q": "Time Use", "id": "survey:TU", "search": BLS_SURVEY, "exact": BLS_SURVEY},
}
for _key, _id, _host in (("smithsonian", "10.25573/data.9922148", "smithsonian.figshare.com"),
                         ("crick", "10.25418/crick.24962133.v1", "crick.figshare.com"),
                         ("janelia", "10.25378/janelia.6845348.v4", "janelia.figshare.com"),
                         ("usda", "10.15482/usda.adc/35043409.v1", "agdatacommons.nal.usda.gov")):
    _row = {"type": "dois", "id": _id, "attributes": {"doi": _id, "state": "findable", "url": "https://" + _host + "/example",
                                                       "titles": [{"title": "Synthetic Public Dataset"}], "publicationYear": 2024}}
    FIXTURES[_key] = {"q": "dataset", "id": _id, "search": {"data": [_row]}, "exact": {"data": _row}}
DATACITE = ("smithsonian", "crick", "janelia", "usda")


def next_kit(key, items):
    return Kit(key, items, start=1)


class RepositoryProfiles(unittest.TestCase):
    def test_search_and_exact_lookup_use_bounded_get_only(self):
        for key, f in FIXTURES.items():
            with self.subTest(key=key):
                kit = next_kit(key, [f["search"], f["exact"]])
                s = kit.call(key + "_search", {"query": f["q"]})
                self.assertEqual(s["structuredContent"]["records"][0]["id"], f["id"], s)
                kit.advance()
                x = kit.call(key + "_record", {"id": f["id"]})
                self.assertEqual(x["structuredContent"]["record"]["id"], f["id"], x)
                for c in kit.calls:
                    self.assertEqual(origin(c["url"]), finder.PROFILES[key]["origin"])
                    self.assertEqual(c["method"], "GET")

    def test_private_query_and_path_injection_send_nothing(self):
        for key, f in FIXTURES.items():
            with self.subTest(key=key):
                kit = next_kit(key, [])
                for rid in ("https://evil.test", "../secret", f["id"] + "/../bad", "%2fsecret"):
                    self.assertTrue(kit.call(key + "_record", {"id": rid})["isError"])
                self.assertTrue(kit.call(key + "_search", {"query": "api_key=secret"})["isError"])
                self.assertEqual(kit.calls, [])

    def test_malformed_search_and_exact_responses_fail_closed(self):
        for key, f in FIXTURES.items():
            with self.subTest(key=key):
                kit = next_kit(key, [{}, {}])
                self.assertTrue(kit.call(key + "_search", {"query": f["q"]})["isError"])
                kit.advance()
                self.assertTrue(kit.call(key + "_record", {"id": f["id"]})["isError"])

    def test_stdio_lists_two_read_only_tools(self):
        for key in FIXTURES:
            with self.subTest(key=key):
                x = subprocess.run([sys.executable, "-I", "-B", "finder.py", key], cwd=HERE, capture_output=True, text=True,
                                   input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n", timeout=10)
                self.assertEqual(x.returncode, 0, x.stderr)
                tools = json.loads(x.stdout)["result"]["tools"]
                self.assertEqual([t["name"] for t in tools], [key + "_search", key + "_record"])
                self.assertTrue(all(t["annotations"]["readOnlyHint"] and t["title"] for t in tools))
                self.assertTrue(all(p["description"] for t in tools for p in t["inputSchema"]["properties"].values()))

    def test_blm_exact_folder_lists_only_scoped_services(self):
        kit = next_kit("blm", [{"services": [{"name": "Elsewhere/Example", "type": "MapServer"}]}])
        self.assertTrue(kit.call("blm_record", {"id": "Cadastral"})["isError"])

    def test_bls_series_observations_keep_reported_values(self):
        rid = "LNS14000000"
        data = {"status": "REQUEST_SUCCEEDED", "Results": {"series": [{"seriesID": rid, "data": [
            {"year": "2024", "period": "M01", "periodName": "January", "value": "3.7", "footnotes": [{}]}]}]}}
        r = next_kit("bls", [data]).call("bls_record", {"id": rid})
        self.assertEqual(r["structuredContent"]["record"]["observations"][0]["value"], "3.7")

    def test_bls_says_when_its_daily_limit_is_used_up(self):
        spent = {"status": "REQUEST_NOT_PROCESSED", "responseTime": 0, "Results": {}, "message": [
            "Request could not be serviced, as the daily threshold for total number of requests allocated to the user "
            "with registration key  has been reached."]}
        kit = next_kit("bls", [spent, spent, dict(spent, message=["Another reason"]), dict(spent, message=None)])
        said = []
        for name, args in (("bls_search", {"query": "Time Use"}), ("bls_record", {"id": "survey:TU", "language": "fr"}),
                           ("bls_search", {"query": "Time Use"}), ("bls_search", {"query": "Time Use"})):
            answer = kit.call(name, args)
            self.assertTrue(answer["isError"])
            said.append(answer["content"][0]["text"])
            kit.advance()
        daily, schema = finder.ERROR_TEXT["daily"], finder.ERROR_TEXT["schema"]
        self.assertEqual(said, [daily, finder.say(daily, "fr"), schema, schema])

    def test_epa_query_prevents_path_separator_injection(self):
        kit = next_kit("epa", [])
        self.assertTrue(kit.call("epa_search", {"query": "name/equals/other"})["isError"])
        self.assertEqual(kit.calls, [])

    def test_epa_names_that_its_service_cannot_read_are_explained_and_not_sent(self):
        kit = next_kit("epa", [EPA])
        for name in ("Johnson & Johnson", "St. Louis", "O'Reilly"):
            for language in finder.LANGUAGES:
                said = kit.call("epa_search", {"query": name, "language": language})
                self.assertTrue(said["isError"])
                self.assertEqual(said["content"][0]["text"], finder.say(finder.ERROR_TEXT["facility_name"], language))
        self.assertEqual(kit.calls, [])
        self.assertNotIn("isError", kit.call("epa_search", {"query": "Dow, Inc"}))
        self.assertIn("/facility_name/contains/DOW%2C%20INC/", kit.calls[0]["url"].path)

    def test_a_pasted_record_page_reads_as_its_id(self):
        for key, link, rid in (("noaa", "https://tidesandcurrents.noaa.gov/stationhome.html?id=9414290", "9414290"),
                               ("blm", "https://gis.blm.gov/natl/rest/services/Cadastral/", "Cadastral"),
                               ("smithsonian", "https://doi.org/10.25573/DATA.9922148", "10.25573/data.9922148"),
                               ("usda", "doi:10.15482/usda.adc/35043409.v1", "10.15482/usda.adc/35043409.v1")):
            with self.subTest(key=key):
                kit = next_kit(key, [FIXTURES[key]["exact"]])
                self.assertEqual(kit.call(key + "_record", {"id": link})["structuredContent"]["record"]["id"], rid)
        read = finder.PROFILES["osti"]["normalizeID"]
        for link in ("https://www.osti.gov/biblio/1846021", "https://www.osti.gov/biblio/1846021-photovoltaic-data",
                     "https://www.osti.gov/servlets/purl/1846021"):
            self.assertEqual(read(link), "1846021")
        for other in ("https://example.org/biblio/1846021", "https://www.osti.gov/biblio/1846021/../1"):
            self.assertEqual(read(other), other)

    def test_datacite_rejects_other_hosts_unfindable_records_and_mismatched_dois(self):
        for key in DATACITE:
            with self.subTest(key=key):
                f = FIXTURES[key]
                r = f["exact"]["data"]

                def patch(**attrs):
                    return {"data": dict(r, attributes=dict(r["attributes"], **attrs))}
                kit = next_kit(key, [patch(url="https://example.org/wrong"), patch(state="draft"), patch(doi="10.9999/other")])
                for _ in range(3):
                    self.assertTrue(kit.call(key + "_record", {"id": f["id"]})["isError"])
                    kit.advance()

    def test_directory_rows_are_checked_before_matching_and_pagination(self):
        for key in ("noaa", "blm", "bls"):
            with self.subTest(key=key):
                def build(items):
                    return ({"stations": items} if key == "noaa" else {"folders": items} if key == "blm" else
                            {"status": "REQUEST_SUCCEEDED", "Results": {"survey": items}})

                def make(i):
                    return ({"id": str(1000000 + i), "name": "Example " + str(i)} if key == "noaa" else
                            "Example_" + str(i) if key == "blm" else
                            {"survey_abbreviation": "A" + str(i), "survey_name": "Example " + str(i)})
                valid = [make(i) for i in range(6)]
                data = build([None, valid[0], *valid])
                kit = next_kit(key, [data, data, build(valid[:5]), build([None])])

                def search(page):
                    return kit.call(key + "_search", {"query": "Example", "page": page})
                first = search(1)["structuredContent"]
                self.assertEqual((first["count"], first["skippedCatalogCount"], first["nextPage"], len(first["warnings"])),
                                 (5, 2, 2, 1))
                kit.advance()
                second = search(2)["structuredContent"]
                self.assertEqual((second["count"], second["nextPage"]), (1, None))
                self.assertFalse(any(r["id"] == second["records"][0]["id"] for r in first["records"]))
                kit.advance()
                self.assertIsNone(search(1)["structuredContent"]["nextPage"])
                kit.advance()
                self.assertTrue(search(1)["isError"])

    def test_datacite_keeps_valid_hits_and_omits_malformed_ports_and_private_rows(self):
        for key in DATACITE:
            with self.subTest(key=key):
                f = FIXTURES[key]
                r = f["exact"]["data"]

                def patch(**attrs):
                    return dict(r, attributes=dict(r["attributes"], **attrs))
                port = patch(url=r["attributes"]["url"].replace("/example", ":444/example"))
                hidden = patch(visibility="private")
                kit = next_kit(key, [{"data": [patch(doi=[r["id"]]), port, hidden, r]}, {"data": port}, {"data": hidden}])
                found = kit.call(key + "_search", {"query": f["q"]})["structuredContent"]
                self.assertEqual((found["count"], found["records"][0]["id"], found["omittedCount"]), (1, f["id"], 3))
                for _ in (port, hidden):
                    kit.advance()
                    self.assertTrue(kit.call(key + "_record", {"id": f["id"]})["isError"])

    def test_epa_skips_unverified_rows_and_keeps_raw_page_boundaries(self):
        row = EPA[0]
        kit = next_kit("epa", [[None, row, row, dict(row, VISIBLE=False), {}]])
        page = kit.call("epa_search", {"query": "plant", "page": 2})["structuredContent"]
        self.assertEqual((page["nextPage"], page["count"], page["omittedCount"]), (3, 1, 4))
        self.assertTrue(kit.calls[0]["url"].path.endswith("/6:10/json"))


class ReviewCandidates(unittest.TestCase):
    def test_draft_listing_and_exact_review_coverage(self):
        data = json.loads((HERE / "review-candidates.json").read_text(encoding="utf-8"))
        for key, entry in data.items():
            with self.subTest(key=key):
                app = finder.Finder(key)
                names = [t["name"] for t in app.tools]
                listing, cases = entry["listing_draft"], entry["test_cases"]
                self.assertTrue(len(listing["displayName"]) <= 30 and len(listing["shortDescription"]) <= 30)
                self.assertEqual(listing["category"], "Scientific Research")
                self.assertTrue(len(listing["defaultPrompt"]) <= 3
                                and all(len(p) <= 128 and "\n" not in p for p in listing["defaultPrompt"]))
                self.assertEqual((len(cases["positive"]), len(cases["negative"])), (5, 3))
                self.assertEqual(len({c["prompt"] for c in cases["positive"] + cases["negative"]}), 8)
                self.assertTrue(all(any(c["tools_triggered"].startswith(t) for t in names) and c["expected_behavior"]
                                    for c in cases["positive"]))
                self.assertTrue(all(c["description"] and c["prompt"] for c in cases["negative"]))
                self.assertEqual(entry["native_review_cases_status"], "Not run")
                self.assertEqual(entry["submission_status"], "Not submitted")
                self.assertTrue(all(t["annotations"]["readOnlyHint"] and t["annotations"]["openWorldHint"]
                                    and not t["annotations"]["destructiveHint"] for t in app.tools))


if __name__ == "__main__":
    unittest.main()
