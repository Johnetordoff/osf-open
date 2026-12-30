"""Check the sources in Open Scholarship Finders that ask a university's own repository. No network: every record here is made up."""
from contextlib import closing
import io
import json
import sqlite3
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from scripts import r1_direct
from test_claude_bundle import CONFIG, IDS, SCRIPTS, Offline, Reply

DIRECT = {source["key"]: source for source in CONFIG["scriptsOnly"]}
UC = [key for key, source in DIRECT.items() if source["host"] == "escholarship.org"]
CATALOGS = ["ut-dallas-theses", "tulane-theses"]
UMBC = "umbc-scholarworks"
THESIS = """<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><numberOfRecords>1</numberOfRecords><records><record>
<recordData><mods xmlns="http://www.loc.gov/mods/v3"><titleInfo><title>Tidal marsh survey</title></titleInfo>
<name type="personal" usage="primary"><namePart>Rivera, A.</namePart></name><originInfo><dateIssued>2020</dateIssued></originInfo></mods>
</recordData><recordIdentifier>9912345678</recordIdentifier></record></records></searchRetrieveResponse>"""
PAPER = {"id": "ark:/13030/qtab12cd34", "status": "PUBLISHED", "title": "Tidal marsh survey", "published": "2020-01-02",
         "authors": {"total": 1, "nodes": [{"name": "Rivera, A."}]}}


def search(key, **more):
    return {"action": "search", "source": key, "query": "coral reef", **more}


def site(url):
    """What each site would answer. A record names the campus that it belongs to."""
    host, query = urlsplit(url).netloc, parse_qs(urlsplit(url).query)
    if host == "escholarship.org":
        if "unit(" in query["query"][0]:
            return Reply({"data": {"unit": {"items": {"total": 1, "nodes": [PAPER]}}}})
        return Reply({"data": {"item": dict(PAPER, units=[{"id": "ucb_series", "parents": [{"id": "ucb"}]}])}})
    if host.endswith(".exlibrisgroup.com"):
        reply = Reply({})
        io.BytesIO.__init__(reply, THESIS.encode())
        return reply
    item = {"uuid": IDS[UMBC], "handle": "11603/5", "name": "Tidal marsh survey", "type": "item", "inArchive": True, "discoverable": True,
            "withdrawn": False, "metadata": {"dc.contributor.author": [{"value": "Rivera, A."}], "dc.date.issued": [{"value": "2020"}]},
            "_embedded": {"owningCollection": {"uuid": "b1076c89-bcbc-455c-b2df-ec2af2d813a2"}}}
    return Reply({"_embedded": {"searchResult": {"page": {"totalElements": 1}, "_embedded": {
        "objects": [{"_embedded": {"indexableObject": item}}]}}}} if "/discover/" in url else item)


class Campuses(Offline):
    def test_the_code_and_settings_are_those_of_the_single_plugins(self):
        self.assertEqual({"finder-for-" + key for key in DIRECT}, set(r1_direct.names()))
        settings = {c["id"]: c for c in json.loads((SCRIPTS / "finders/campuses.json").read_text(encoding="utf-8"))}
        self.assertEqual(len(settings), len(DIRECT))
        for key, source in DIRECT.items():
            with self.subTest(key):
                single = r1_direct.OUTPUT / ("finder-for-" + key)
                for here, there in (("finders/campus.py", "finders.py"), ("finder_core.py", "finder_core.py")):
                    self.assertEqual((SCRIPTS / here).read_bytes(), (single / there).read_bytes())
                campus, = json.loads((single / "campuses.json").read_text(encoding="utf-8"))
                self.assertEqual((settings[source["tool"]], campus["repository"]), (campus, source["name"]))

    def test_search_and_exact_lookup(self):
        self.reply = site
        catalog = "https://library.search.tulane.edu/discovery/fulldisplay?context=L&vid=01TUL_INST:Tulane&docid=alma"
        for key, link, note in ((UC[0], "https://escholarship.org/uc/item/", "eScholarship stores no keywords for some items."),
                                (CATALOGS[1], catalog, "Tulane's senior theses and other digital collections are not in it."),
                                (UMBC, "https://mdsoar.org/items/", "Search can also list items that another member only shares here.")):
            with self.subTest(key):
                found, checked = self.ask(search(key), {"action": "record", "source": key, "id": IDS[key]})
                for record in found["result"]["records"][0], checked["result"]["record"]:
                    self.assertEqual((record["id"], record["title"], record["url"], record["authors"], record["date"][:4]),
                                     (IDS[key], "Tidal marsh survey", link + IDS[key], ["Rivera, A."], "2020"))
                self.assertIn(note, " ".join(found["result"]["warnings"]))

    def test_the_index_that_the_guide_names_for_titles_can_be_searched(self):
        guide = (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("use `S4306400115`, an index of all of eScholarship", guide)
        index = self.find.resolve("S4306400115")
        self.assertEqual((index["name"], index["host"]), ("eScholarship (California Digital Library)", "api.openalex.org"))

    def test_a_record_of_another_campus_is_refused(self):
        self.reply = site  # The made-up paper belongs to Berkeley.
        other, = self.ask({"action": "record", "source": "ucsf-escholarship", "id": "ab12cd34"})
        self.assertIn("could not be confirmed", other["error"])

    def test_only_these_sources_use_the_name_that_was_checked_live(self):
        names = {}

        def answer(_opener, request, *_args, **_kwargs):
            names[urlsplit(request.full_url).netloc] = request.get_header("User-agent")
            raise URLError("offline")
        with patch("urllib.request.OpenerDirector.open", answer):
            self.ask(*map(search, ("figshare", UC[0], *CATALOGS, UMBC, "mendeley-data", "gsk")))
        ours = {DIRECT[key]["host"] for key in (UC[0], *CATALOGS, UMBC)}
        self.assertEqual({names.pop(host) for host in ours}, {"research-metadata-check/1.0"})
        self.assertEqual(set(names), {"api.figshare.com", "api.datacite.org", "clinicaltrials.gov"})
        self.assertEqual(set(names.values()), {self.find.finder_core.USER_AGENT})
        self.assertNotIn("research-metadata-check", self.find.finder_core.USER_AGENT)


class Limits(Offline):
    def test_the_four_campuses_share_two_requests_a_minute(self):
        self.reply = site
        answers = self.ask(*map(search, UC))
        self.assertEqual(self.gaps(), [4.5])
        self.assertEqual(["temporarily limited" in a.get("error", "") for a in answers], [False, False, True, True])
        self.load()
        late, = self.ask(search(UC[0]))
        self.assertIn("temporarily limited", late["error"])
        self.assertEqual(self.sent, [])
        self.waited += 61
        self.assertIn("result", self.ask(search(UC[0]))[0])

    def test_a_catalog_gets_one_request_in_ten_seconds_also_from_the_next_run(self):
        self.reply = site
        for key in CATALOGS:
            with self.subTest(key):
                self.ask(search(key), {"action": "record", "source": key, "id": IDS[key]})
                self.assertEqual(self.gaps(), [10])
                last = self.log[-1][2]
                self.waited += 3
                self.load()
                self.ask(search(key, page=2))
                self.assertEqual(self.log[0][2] - last, 10)
        self.waited += 10
        self.ask(*map(search, CATALOGS))
        self.assertEqual(self.gaps(), [0])  # Two libraries, two sites.

    def test_a_clock_that_was_set_back_does_not_stop_a_catalog(self):
        self.ask(search(CATALOGS[0]))
        self.load()
        self.waited -= 86400
        before = self.waited
        self.ask(search(CATALOGS[0]))
        self.assertEqual(self.log[0][2] - before, 60)

    def test_without_the_file_a_catalog_waits_and_escholarship_gets_nothing(self):
        with patch("sqlite3.connect", side_effect=sqlite3.OperationalError):
            self.ask(search(CATALOGS[0]))
            self.assertEqual([time for _, _, time in self.log], [10])
            closed, = self.ask(search(UC[0]))
        self.assertIn("temporarily limited", closed["error"])
        self.assertEqual(self.sent, [])

    def test_a_refusal_holds_for_an_hour_also_in_later_runs(self):
        for key in UC[0], CATALOGS[0], UMBC:
            with self.subTest(key):
                host = DIRECT[key]["host"]
                self.reply = lambda url: Reply({}, 403) if host in url else site(url)
                refused, again, other = self.ask(search(key), search(key), search("tulane-theses"))
                self.assertIn("not available right now", refused["error"])
                self.assertIn("temporarily limited", again["error"])
                self.assertIn("result", other)
                self.assertEqual(sorted(urlsplit(url).netloc for url in self.sent), sorted([host, "tulane.alma.exlibrisgroup.com"]))
                self.reply = site
                self.load()
                self.waited += 3500
                self.assertIn("temporarily limited", self.ask(search(key))[0]["error"])
                self.assertEqual(self.sent, [])
                self.waited += 200
                self.assertIn("result", self.ask(search(key))[0])

    def test_a_site_that_asks_for_a_pause_gets_no_further_request(self):
        self.reply = lambda url: Reply({}, 429, **{"retry-after": "30"})
        first, second = self.ask(search(UC[0]), search(UC[1]))
        self.assertEqual((first["retryAfter"], second["retryAfter"], len(self.sent)), ("30", "30", 1))
        self.assertIn("Not sent", second["error"])

    def test_the_file_holds_only_sites_and_times(self):
        self.ask(*map(search, ("zenodo", "osti", "figshare")))
        self.assertEqual(list(self.cache.rglob("*")), [])  # No other source needs it.
        self.reply = lambda url: Reply({}, 403) if "mdsoar" in url else site(url)
        self.ask(*map(search, (UC[0], *CATALOGS, UMBC)))
        file, = (path for path in self.cache.rglob("*") if path.is_file())
        with closing(sqlite3.connect(file)) as db:
            tables = [name for name, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
            rows = [row for name in tables for row in db.execute(f"SELECT * FROM {name}")]
        self.assertEqual({host for host, _ in rows}, {source["host"] for source in DIRECT.values()})
        self.assertTrue(all(isinstance(time, int) for _, time in rows))
        self.assertNotIn(b"coral", file.read_bytes())
