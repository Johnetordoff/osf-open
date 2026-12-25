"""Offline regression. Public example identifiers are inputs, never proof of uptime."""
import csv
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

HERE = Path(__file__).resolve().parent
fs = runpy.run_path(str(HERE / "finder_smoke.py"))
Problem, Budget = fs["Problem"], fs["Budget"]
cases = fs["catalog"]()


def respond(case, *, search=None, lookup=None, read_only=True):
    record = {"id": case["id"], "title": case["title"], "url": case["source"]}
    replies = [
        {"serverInfo": {"name": "test"}, "protocolVersion": fs["PROTOCOL"], "capabilities": {"tools": {}}},
        None,
        {"tools": [{"name": name, "annotations": {"readOnlyHint": read_only}}
                   for name in (case["search"], case["lookup"])]},
        {"structuredContent": {"records": search if search is not None else [{"id": "other"}, record]}},
        {"content": [{"type": "text", "text": json.dumps({"record": lookup or record})}]},
    ]
    calls = []

    def send(msg):
        calls.append(msg)
        data = replies.pop(0)
        if data is not None:
            return {"jsonrpc": "2.0", "id": msg["id"], "result": data}
    return calls, send


class FinderChecks(unittest.TestCase):
    def setUp(self):
        self.case = cases["zenodo"]
        self.budget = Budget("example")
        self.budget.pause = 0

    def test_a_local_finder_is_timed_per_answer_and_not_while_it_waits_its_turn(self):
        server = "import sys, time\nfor line in sys.stdin:\n    if 'hang' in line:\n        time.sleep(30)\n    print('{}', flush=True)\n"
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "runtime.py").write_text(server, encoding="utf-8")
            with patch.dict(fs["check_one"].__globals__, ROOT=Path(folder), ANSWER_TIME=2), fs["local"](["runtime.py"]) as send:
                self.assertEqual(send({"id": 1}), {})
                time.sleep(2.5)  # Other checks have the turn.
                self.assertEqual(send({"id": 2}), {})
                started = time.monotonic()
                with self.assertRaises(Problem) as stopped:
                    send({"id": 3, "method": "hang"})
                self.assertEqual(stopped.exception.code, "stdio_response")
                self.assertLess(time.monotonic() - started, 20)

    def test_roster(self):
        campus = [c for c in cases.values() if c["group"] == "campus" and "campus" in c]
        self.assertEqual({c["campus"] for c in campus}, {f"{i:03}" for i in range(1, 188)})
        self.assertEqual(len(campus), 187)
        for c in campus:
            self.assertTrue(c["url"].endswith("/campus/" + c["campus"] + "/mcp"))
            self.assertRegex(c["ror"], "^0[a-z0-9]{8}$")
        self.assertIn("r1-all", cases)

    def test_local_inventory(self):
        root = HERE.parent
        with (root / "university/profiles.tsv").open() as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                case = cases["local-" + row["slug"]]
                self.assertEqual(case["args"]["source"], row["id"])
        with (root / "university/queue_profiles.tsv").open() as stream:
            queued = {row["slug"] for row in csv.DictReader(stream, delimiter="\t")}
        self.assertEqual(queued, {key.removeprefix("local-") for key, c in cases.items()
                                  if c.get("stdio", [""])[0].startswith("plugins/claude/")})
        for slug in json.loads((root / "institutional-finders/profiles.json").read_text()):
            self.assertIn("local-institution-" + slug, cases)
        for plugin in (root / "plugins").glob("finder-for-*/"):
            if (plugin / "runtime.py").is_file():
                self.assertIn("local-" + plugin.name.removeprefix("finder-for-"), cases)
        for slug in json.loads((root / "european-finders/profiles.json").read_text()):
            self.assertIn("eu-" + slug, cases)

    def test_scripts_of_the_bundle_answer_the_runner(self):
        """Sources that exist only as scripts in Open Scholarship Finders. Asks for the tools and contacts no site."""
        listed = json.loads((HERE.parent / "scripts/claude_bundle.json").read_text(encoding="utf-8"))["sources"]
        scripts = {"open_data", "specimens", "gnomad", "genie", "us_research"}
        bridged = {key: c for key, c in cases.items() if c.get("stdio", [""])[0] == "analytics/bundle_source.py"}
        self.assertEqual({"local-" + s["key"] for s in listed if s.get("finder") in scripts} | {"local-osf-study"}, set(bridged))
        for key, case in bridged.items():
            with self.subTest(key), fs["local"](case["stdio"]) as send:
                hello = fs["rpc"](send, 1, "initialize", protocolVersion=fs["PROTOCOL"], capabilities={}, clientInfo={})
                self.assertEqual(hello["protocolVersion"], fs["PROTOCOL"])
                fs["rpc"](send, None, "notifications/initialized")
                tools = {t["name"]: t["annotations"] for t in fs["rpc"](send, 3, "tools/list")["tools"]}
                self.assertTrue(tools[case["search"]]["readOnlyHint"] and tools[case["lookup"]]["readOnlyHint"])

    def test_catalog_and_selectors(self):
        public = fs["select"](cases, ["public", "zenodo"])
        self.assertEqual(len(public), len({c["url"] for c in public}))
        self.assertTrue(all("site" not in c and "stdio" not in c for c in public))
        everything = fs["select"](cases, ["all"])
        packages = fs["select"](cases, ["standalone"])
        self.assertEqual(len(everything) + len(packages), len(cases))
        self.assertFalse([c["key"] for c in everything if c["group"] == "standalone"], "187 more DataCite pairs need asking")
        with self.assertRaises(Problem):
            fs["select"](cases, ["no-such-finder"])
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(fs["main"](["--list"]), 0)
        self.assertEqual(len(out.getvalue().splitlines()), len(everything))

    def test_actual_pair_with_an_unrelated_first_hit(self):
        calls, send = respond(self.case)
        report = {}
        fs["verify"](self.case, send, self.budget, report)
        self.assertEqual(report["status"], "pass")
        self.assertEqual([r["method"] for r in calls], ["initialize", "notifications/initialized",
                                                        "tools/list", "tools/call", "tools/call"])
        self.assertNotIn("id", calls[1])
        self.assertEqual(calls[-1]["params"]["arguments"], self.case["lookup_args"])

    def test_standalone_packages_check_the_university(self):
        rows = [c for c in cases.values() if c["group"] == "standalone"]
        self.assertEqual({c["key"] for c in rows}, {f"standalone-{i:03}" for i in range(1, 188)})
        hosted = {c["campus"]: c for c in cases.values() if "campus" in c}
        for c in rows:
            route = hosted[c["key"][-3:]]
            self.assertEqual("dc:" + c["id"], route["id"].lower())
            self.assertIn(route["ror"], c["rors"])
            self.assertNotRegex(c["title"], "</?(?:b|i|sub|sup)>|&amp;")
        case = cases["standalone-001"]
        record = {"id": case["id"], "title": case["title"], "url": case["source"]}
        for affiliation, code in (({"ror": "https://ror.org/" + case["rors"][0]}, None),
                                  ({"ror": "https://ror.org/05bnh6r87"}, "wrong_campus"), (None, "wrong_campus")):
            found = {"records": [dict(record, affiliation=affiliation)]}
            if code is None:
                self.assertEqual(fs["match"](found, case)[0], case["id"])
                continue
            with self.assertRaises(Problem) as caught:
                fs["match"](found, case)
            self.assertEqual(str(caught.exception), code)

    def test_a_standalone_package_is_built_and_answers(self):
        with fs["local"](cases["standalone-019"]["stdio"]) as send:
            hello = fs["rpc"](send, 1, "initialize", protocolVersion=fs["PROTOCOL"], capabilities={},
                              clientInfo={"name": "t", "version": "1"})
            self.assertEqual(hello["serverInfo"]["title"], "Finder for Cornell University")
            self.assertIn("r1_search", [t["name"] for t in fs["rpc"](send, 2, "tools/list")["tools"]])

    def test_reports_say_how_long_a_failure_took(self):
        row = dict(key="r1-002", group="campus", stage="search", status="fail", reason="source_offline", ms=15640)
        self.assertIn("`r1-002` fail at search (source_offline) after 15.6 s",
                      fs["summary"]({"started_utc": "x", "results": [row]}))

    def test_no_lookup_on_empty_unrelated_or_untrusted_search(self):
        for rows, ro in [([], True), ([{"id": "wrong"}], True), (None, False)]:
            calls, send = respond(self.case, search=rows, read_only=ro)
            with self.assertRaises(Problem):
                fs["verify"](self.case, send, self.budget, {})
            self.assertLess(len(calls), 5)

    def test_lookup_must_match_all_fields(self):
        for field in ("id", "title", "url"):
            record = dict(id=self.case["id"], title=self.case["title"], url=self.case["source"])
            record[field] += "x"
            _, send = respond(self.case, lookup=record)
            with self.assertRaises(Problem):
                fs["verify"](self.case, send, self.budget, {})

    def test_scope_and_partial_coverage(self):
        c = cases["r1-001"]
        rec = dict(id=c["id"], title=c["title"], url=c["source"],
                   campusKeys=[c["campus"]], organizationIDs=[c["ror"]])
        data = dict(requested=1, queried=1, failed=[], partial=False, records=[rec])
        fs["match"](data, c)
        for changed in (dict(data, partial=True), dict(data, queried=0), dict(data, failed=["002"]),
                        dict(data, records=[dict(rec, organizationIDs=["other"])]),
                        dict(data, records=[dict(rec, campusKeys=["101"])])):
            with self.assertRaises(Problem):
                fs["match"](changed, c)
        with self.assertRaisesRegex(Problem, "partial_scope"):
            fs["match"](data, cases["r1-all"])

    def test_directory_needs_exact_title_and_scoped_openalex_id(self):
        c = dict(cases["local-mit-dspace"], title="Title", lookup_args={"id": "{id}"})
        c.pop("id", None)
        rec = dict(id="W123", title="Title", url="https://openalex.org/W123")
        data = dict(source=c["args"]["source"], records=[rec])
        hit = fs["match"](data, c)
        self.assertEqual(hit[0], "W123")
        for changed in (dict(data, source="S999"), dict(data, records=[rec, rec]),
                        dict(data, records=[dict(rec, id="W900", url="https://openalex.org/W900")])):
            with self.assertRaises(Problem):
                fs["match"](changed, c, expected=hit)

    def test_provider_reserve_and_redaction(self):
        calls = []

        def throttled(msg):
            calls.append(msg)
            return {"jsonrpc": "2.0", "id": 4,
                    "result": {"isError": True, "structuredContent": {"error": "limit"}}}

        for code in ("cooldown", "reserved"):
            with self.assertRaisesRegex(Problem, code):
                self.budget.call(throttled, 4, "search", {})
        self.assertEqual(len(calls), 1)
        for result in ({"_meta": {"rateLimited": True}, "structuredContent": {}},
                       {"structuredContent": {"status": "throttled"}},
                       {"isError": True, "content": [{"type": "text", "text": "HTTP 429 sensitive"}]}):
            with self.assertRaisesRegex(Problem, "cooldown"):
                fs["decode"](result)
        self.assertFalse(Budget("different").stopped)

    def test_shared_site_pause_does_not_stop_the_upstream(self):
        def reply(payload):
            return lambda msg: {"jsonrpc": "2.0", "id": 4, "result": payload}

        throttled = reply({"isError": True, "structuredContent": {"outcome": "throttled", "records": []}})
        site = fs["Site"](0)
        with self.assertRaisesRegex(Problem, "site_cooldown"):
            self.budget.call(throttled, 4, "search", {}, site)
        self.assertTrue(site.stopped)
        self.assertIsNone(self.budget.stopped)
        # The next Finder on that site is deferred without a request. Others continue.
        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError):
            row = fs["check"](cases["dandi"], self.budget, {}, site)
        self.assertEqual((row["status"], row["reason"]), ("deferred", "site_cooldown"))
        ok = reply({"structuredContent": {"records": []}})
        self.assertEqual(self.budget.call(ok, 4, "search", {}), {"records": []})
        # A deadline from the upstream still stops every route to it.
        timed = reply({"isError": True, "structuredContent": {"error": "limit", "retryAt": "2027-01-02T12:30:00Z"}})
        with self.assertRaisesRegex(Problem, "cooldown"):
            self.budget.call(timed, 4, "search", {}, fs["Site"](0))
        self.assertTrue(self.budget.stopped)

    def test_shared_sites_are_spaced(self):
        hosts = {c["url"].split("/")[2] for c in cases.values() if c["group"] in ("regional", "repositories")}
        self.assertEqual(hosts, set(fs["SITE_PAUSE"]))
        site = fs["Site"](20)
        send = lambda msg: {"jsonrpc": "2.0", "id": 4, "result": {"structuredContent": {"records": []}}}
        with patch("time.sleep") as sleep, patch("time.monotonic", return_value=100):
            site.call(send, 4, "search", {})
            site.call(send, 4, "lookup", {})
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [0, 20])

    def test_failures_name_a_fixed_cause_only(self):
        for text, code in (("private OSF API returned HTTP 500; x", "source_http_500"),
                           ("The repository redirected the lookup.", "source_redirected"),
                           ("aborted due to timeout", "source_timeout"),
                           ("Could not connect to the repository.", "source_unreachable"),
                           ("Search is unavailable. Try again later.", "source_offline"),
                           ("private detail", "tool_error")):
            for reply in ({"content": [{"type": "text", "text": text}]},
                          {"structuredContent": {"error": "failed", "message": text}}):
                with self.assertRaises(Problem) as caught:
                    fs["decode"](dict(reply, isError=True))
                self.assertEqual(str(caught.exception), code)

    def test_preserve_server_deadline_and_source_hold(self):
        payload = {"error": "limit", "retryAt": "2027-01-02T12:30:00Z"}
        with self.assertRaises(Problem) as caught:
            fs["decode"]({"isError": True, "structuredContent": payload})
        self.assertEqual(caught.exception.until, "2027-01-02T12:30:00+00:00")
        self.assertEqual(Problem("reserved", caught.exception.until).until, caught.exception.until)
        self.assertIsNone(Problem("reserved", "untrusted text").until)
        bc = fs["check"](cases["boston-college-dataverse"], self.budget, {})
        self.assertEqual(bc["reason"], "source_page_hold")

    def test_http_errors_no_redirects_or_body_echo(self):
        self.assertIsNone(fs["NoRedirect"]().redirect_request())
        with self.assertRaises(Problem):
            fs["Remote"]("https://other.invalid/mcp")
        for status in (429, 503, 403, 302):
            transport = fs["Remote"](self.case["url"])
            with patch.object(transport, "open", side_effect=HTTPError(
                    transport.url, status, "sensitive", {"Retry-After": "120"}, None)) as op:
                with self.assertRaises(Problem) as caught:
                    transport({"id": 1, "method": "initialize"})
                self.assertEqual(op.call_count, 1)
                self.assertNotIn("sensitive", str(caught.exception))
                self.assertEqual(bool(caught.exception.until), status in (429, 503))

    def test_malformed_rpc(self):
        for reply in (None, {}, {"jsonrpc": "2.0", "id": True, "result": {}},
                      {"jsonrpc": "2.0", "id": 1, "error": {}, "result": {}}):
            with self.assertRaises(Problem):
                fs["rpc"](lambda msg: reply, 1, "initialize")

    def test_inaccessible_cases_are_visible_and_nonzero(self):
        blocked = fs["select"](cases, ["connected", "manual", "draft"])
        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError), redirect_stdout(StringIO()):
            for c in blocked:
                self.assertEqual(fs["check"](c, self.budget, {})["status"], "blocked")
            self.assertNotEqual(fs["main"](["manual"]), 0)


if __name__ == "__main__":
    unittest.main()
