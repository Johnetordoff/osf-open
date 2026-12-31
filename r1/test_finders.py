"""Offline checks for the 187 R1 university Finders. No network: fetch is stubbed.

Run from the repository root: python3 -B -m unittest discover -s r1
"""
import asyncio
import copy
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts/finders"))
import finder_core as core  # noqa: E402
from affiliation import affiliation_provider, ror_id  # noqa: E402

CAMPUSES = [c for c in json.loads((ROOT / "analytics/finder_cases/campus.json").read_text(encoding="utf-8")) if c.get("campus")]


def item(doi, title, ror, state="findable", scheme="ROR", contributor=False):
    person = {"name": "Example, Author", "affiliation": [{"name": "Example", "affiliationIdentifier": "https://ror.org/" + ror,
                                                          "affiliationIdentifierScheme": scheme}]}
    return {"type": "dois", "id": doi, "attributes": {
        "doi": doi, "state": state, "titles": [{"title": title}], "publicationYear": 2024, "publisher": "Example Repository",
        "creators": [{"name": "Other, Person"}] if contributor else [person], "contributors": [person] if contributor else []}}


class Stub:
    """Replace finder_core.fetch with canned JSON replies and record each request URL."""

    def __init__(self, test, reply):
        self.urls, self.reply = [], reply
        saved = core.fetch
        test.addCleanup(setattr, core, "fetch", saved)
        core.fetch = self

    def __call__(self, url, _deadline, method="GET", body=None, headers=None):
        self.urls.append(url)
        data = self.reply(len(self.urls))
        if isinstance(data, Exception):
            raise data
        return core.Response(200, {}, [json.dumps(data).encode()])


def client(campus, rors=None):
    provider = dict(key="r1", name=campus["name"], institution=campus["name"], rors=rors or [campus["ror"]],
                    idHelp="A DOI.", interval=0)
    dispatch = core.dispatcher(core.repository_options(affiliation_provider(**provider)))

    def call(operation, args):
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "r1_" + operation, "arguments": args}}
        return asyncio.run(dispatch(message))["result"]
    return call


class R1Finders(unittest.TestCase):
    def test_campus_routes(self):
        self.assertEqual(len(CAMPUSES), 187)
        self.assertEqual(len({c["ror"] for c in CAMPUSES}), 187)
        for c in CAMPUSES:
            self.assertEqual(ror_id(c["ror"]), c["ror"], c["name"])
            self.assertRegex(c["id"], r"^dc:10\.", c["name"])
        self.assertEqual(ror_id("https://ror.org/05BNH6R87"), "05bnh6r87")
        self.assertIsNone(ror_id("05bnh6r8"))
        self.assertIsNone(ror_id("https://example.org/05bnh6r87"))

    def test_each_campus_keeps_its_own_record(self):
        response = {}
        stub = Stub(self, lambda _n: response["value"])
        for i, c in enumerate(CAMPUSES):
            # Some known records list several campuses; compare against one with a different DOI.
            j = i + 1
            while CAMPUSES[j % len(CAMPUSES)]["id"].lower() == c["id"].lower():
                j += 1
            other = CAMPUSES[j % len(CAMPUSES)]
            doi, other_doi = c["id"][3:].lower(), other["id"][3:].lower()
            call = client(c)
            response["value"] = {"data": [item(doi, c["title"], c["ror"]), item(other_doi, other["title"], other["ror"])],
                                 "meta": {"total": 2}}
            found = call("search", {"query": c["args"]["query"], "limit": 5})["structuredContent"]
            self.assertEqual(found["count"], 1, c["name"])
            self.assertEqual(found["records"][0]["doi"], doi)
            self.assertEqual(found["records"][0]["affiliation"]["ror"], "https://ror.org/" + c["ror"])
            self.assertEqual(found["omittedCount"], 1)
            sent = urllib.parse.urlsplit(stub.urls[-1])
            params = dict(urllib.parse.parse_qsl(sent.query))
            self.assertEqual(sent.scheme + "://" + sent.netloc + sent.path, "https://api.datacite.org/dois")
            self.assertEqual(params["affiliation-id"], c["ror"])
            self.assertEqual(params["affiliation"], "true")
            response["value"] = {"data": item(doi, c["title"], c["ror"], contributor=True)}
            record = call("record", {"id": "https://doi.org/" + doi})["structuredContent"]
            self.assertEqual(record["record"]["title"], core.clean(c["title"], 500), c["name"])
            response["value"] = {"data": item(other_doi, other["title"], other["ror"])}
            self.assertTrue(call("record", {"id": other_doi})["isError"], c["name"] + " accepted another campus")

    def test_a_second_ror_is_searched_and_verified(self):
        extra = json.loads((HERE / "extra-ror.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(extra), ["037", "115"])
        for campus, more in extra.items():
            c = next(x for x in CAMPUSES if x["campus"] == campus)
            doi = "10.1234/second-" + campus
            stub = Stub(self, lambda n: {"data": [item(doi, "Second ID record", more[0])], "meta": {"total": 1}} if n == 1
                        else {"data": item(doi, "Second ID record", more[0])})
            call = client(c, [c["ror"], *more])
            found = call("search", {"query": "health"})["structuredContent"]
            self.assertEqual(found["count"], 1, c["name"])
            self.assertEqual(found["records"][0]["affiliation"]["ror"], "https://ror.org/" + more[0])
            # DataCite's filter reads one ID, so a campus with two names both in the query.
            sent = self.sent(stub.urls[0])
            self.assertNotIn("affiliation-id", sent)
            either = '("https://ror.org/%s" OR "https://ror.org/%s")' % (c["ror"], more[0])
            self.assertEqual(sent["query"], "(health) AND (creators.affiliation.affiliationIdentifier:" + either
                             + " OR contributors.affiliation.affiliationIdentifier:" + either + ")")
            self.assertTrue(call("record", {"id": doi + "-x"})["isError"])

    @staticmethod
    def sent(url):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))

    def test_a_pasted_title_is_searched_as_words(self):
        """DataCite reads the query as search syntax. A title must not name a field, a pattern or half a bracket."""
        c = CAMPUSES[0]
        stub = Stub(self, lambda _n: {"data": [], "meta": {"total": 0}})
        for typed, words in [
                ("COVID-19: impact (2020) [review]", "COVID-19 impact 2020 review"),
                ("What works? A \"machine learning\" review", 'What works A "machine learning" review'),
                ("SEARCH AND RESCUE OR NOT", "SEARCH RESCUE or not"), ('An open "quote', "An open quote"),
                ("R&D – now", "R&D now"), ("-minus +plus wild* fuzzy~2", "minus plus wild fuzzy 2"),
                ("10.5281/zenodo.123", "10.5281/zenodo.123"), ("المياه والصحة", "المياه والصحة"), ("水质：研究", "水质：研究"),
                ("Вода и здоровье?", "Вода и здоровье")]:
            self.assertFalse(client(c)("search", {"query": typed}).get("isError"), typed)
            self.assertEqual(self.sent(stub.urls[-1])["query"], words)
        count = len(stub.urls)
        self.assertTrue(client(c)("search", {"query": "?!"})["isError"])
        self.assertEqual(len(stub.urls), count, "nothing to search for, so nothing is sent")
        # Every known record is found by its own title, so no title may lose a word on the way.
        for c in CAMPUSES:
            title = core.clean(c["title"], 160)
            kept = "".join(filter(str.isalnum, core.query_words(title))).lower()
            typed = "".join(filter(str.isalnum, title.replace(" AND ", " "))).lower()
            self.assertEqual(kept, typed, c["name"])

    def test_search_asks_only_for_the_fields_it_reads(self):
        c = CAMPUSES[0]
        full = dict(item("10.1234/a", "A record", c["ror"], contributor=True))
        full["attributes"].update(types={"resourceTypeGeneral": "Dataset"}, version="2", rightsList=[{"rights": "CC0"}])
        stub = Stub(self, lambda _n: {"data": [full], "meta": {"total": 1}})
        whole = client(c)("search", {"query": "water"})["structuredContent"]["records"]
        fields = self.sent(stub.urls[0])["fields[dois]"].split(",")
        self.assertNotIn("descriptions", fields)
        Stub(self, lambda _n: {"data": [dict(full, attributes={k: v for k, v in full["attributes"].items() if k in fields})],
                               "meta": {"total": 1}})
        self.assertEqual(client(c)("search", {"query": "water"})["structuredContent"]["records"], whole)
        self.assertEqual((whole[0]["resourceType"], whole[0]["version"], whole[0]["license"]), ("Dataset", "2", "CC0"))

    def test_unverifiable_records_never_match(self):
        c = next(x for x in CAMPUSES if x["name"] == "Cornell University")
        doi = c["id"][3:].lower()
        cases = [item(doi, c["title"], c["ror"], state="registered"), item(doi, c["title"], c["ror"], scheme="GRID"),
                 dict(item(doi, c["title"], c["ror"]), id="10.9999/other"), item(doi, "", c["ror"])]
        Stub(self, lambda _n: {"data": cases.pop(0)})
        for _ in range(4):
            self.assertTrue(client(c)("record", {"id": doi})["isError"])
        Stub(self, lambda _n: {"data": [item(doi, c["title"], "052w4zt36")]})
        self.assertTrue(client(c)("search", {"query": "water"})["isError"], "all-omitted page must not look empty")
        Stub(self, lambda _n: {"data": [], "meta": {"total": 0}})
        empty = client(c)("search", {"query": "water"})["structuredContent"]
        self.assertEqual(empty["count"], 0)
        self.assertIs(empty["hasMore"], False)

    def test_conflicting_duplicate_citations_are_withheld_for_every_campus(self):
        response = {}
        Stub(self, lambda _n: response["value"])
        for c in CAMPUSES:
            call = client(c)
            doi = "10.1234/fixture"
            first = item(doi, "Original title", c["ror"])
            other = item("10.1234/neighbor", "Unrelated record", c["ror"])
            for field, value in (("titles", [{"title": "Misleading title"}]),
                                 ("creators", [{"name": "Different author", "affiliation": first["attributes"]["creators"][0]["affiliation"]}]),
                                 ("publicationYear", 2023), ("doi", "10.1234/conflicting"),
                                 ("state", "registered")):
                second = copy.deepcopy(first)
                second["attributes"][field] = value
                for pair in ([first, second], [second, first]):
                    with self.subTest(campus=c["campus"], field=field):
                        response["value"] = {"data": [*pair, other], "meta": {"total": 3}}
                        found = call("search", {"query": "water", "limit": 5})["structuredContent"]
                        self.assertEqual([r["doi"] for r in found["records"]], [other["id"]])
                        self.assertEqual(found["omittedCount"], 2)
            response["value"] = {"data": [first, copy.deepcopy(first), other], "meta": {"total": 3}}
            found = call("search", {"query": "water", "limit": 5})["structuredContent"]
            self.assertEqual([r["doi"] for r in found["records"]], [doi, other["id"]])
            self.assertEqual(found["omittedCount"], 1)

    def test_private_or_malformed_input_makes_no_request(self):
        stub = Stub(self, lambda _n: RuntimeError("unexpected request"))
        call = client(CAMPUSES[0])
        for op, args in [("search", {"query": "token: abc"}), ("search", {"query": "https://example.org"}),
                         ("search", {"query": "a@b.example"}), ("search", {"query": "x", "limit": 50}),
                         ("record", {"id": "not a doi"}), ("record", {"id": '10.1/x"y'}),
                         ("compare", {"first": "10.1234/a", "second": "?"})]:
            self.assertTrue(call(op, args)["isError"], json.dumps(args))
        self.assertEqual(stub.urls, [])

    def test_generated_packages_build_and_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            subprocess.run([sys.executable, "-B", str(HERE / "build.py"), "--output", str(out)], check=True,
                           capture_output=True, timeout=120)
            catalog = json.loads((out / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
            self.assertEqual(len(catalog["plugins"]), 187)
            self.assertEqual(len({p["name"] for p in catalog["plugins"]}), 187)
            for entry in catalog["plugins"]:
                folder = out / "plugins" / entry["name"]
                guide = (folder / "README.md").read_text(encoding="utf-8")
                self.assertGreaterEqual(len(guide.split()), 500, entry["name"])
                self.assertIn("https://openscholarshipframework.org/", guide)
                self.assertIn("### Working offline", guide)
                self.assertIn("https://github.com/Johnetordoff/osf-open/issues/205", guide)
                self.assertEqual(entry["version"], json.loads((folder / "plugin.json").read_text())["version"])
            frames = "".join(json.dumps(m) + "\n" for m in [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}])
            for name in ("finder-for-cornell-university", "finder-for-lsu", "finder-for-yale-university"):
                run = subprocess.run([sys.executable, "-I", "-B", str(out / "plugins" / name / "runtime.py")], input=frames,
                                     text=True, capture_output=True, timeout=30, check=True)
                init, listed = sorted(map(json.loads, run.stdout.splitlines()), key=lambda r: r["id"])
                self.assertRegex(init["result"]["serverInfo"]["title"], "^Finder for ", name)
                self.assertEqual([t["name"] for t in listed["result"]["tools"]],
                                 ["r1_search", "r1_record", "r1_cite", "r1_compare", "r1_edit_draft"])
                self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in listed["result"]["tools"]))


if __name__ == "__main__":
    unittest.main()
