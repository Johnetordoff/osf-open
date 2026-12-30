"""Check the edition of Open Scholarship Finders with scripts, which the marketplace installs. No network."""
import ast
import asyncio
import glob
import importlib.util
import io
from itertools import pairwise
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import unquote, urlsplit

from scripts import claude_bundle

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = claude_bundle.OUTPUT
SCRIPTS = PLUGIN / "skills/find-research/scripts"
NOTICE = json.loads((ROOT / "docs/finders/footer.json").read_text(encoding="utf-8"))["en"]
CONFIG = claude_bundle.load()
NAMED = claude_bundle.named(CONFIG)
# An ID in the form each source uses. Sources not listed here take a DOI.
IDS = {"zenodo": "7029064", "figshare": "35472640", "dryad": "10.5061/dryad.x1", "harvard-dataverse": "10.7910/DVN/ABC123",
       "mendeley-data": "10.17632/mp83gpv84b.1", "pangaea": "10.1594/PANGAEA.943818", "internet-archive": "demo-item",
       "arxiv": "1706.03762", "earthdata": "C2586786218-POCLOUD", "sciencebase": "4f4e4770e4b07f02db47e1ac", "osti": "3484888",
       "smithsonian": "10.25573/data.35083114", "usda": "10.15482/usda.adc/34716858.v1", "epa": "0076WLNRCVPMB19",
       "noaa": "8443970", "blm": "recreation", "bls": "survey:CE", "yale-dataverse": "10.60600/YU/HZ2OY5",
       "ucla-dataverse": "10.25346/S6/ABC123", "northwestern-prism": "abcde-12345", "chop-dataverse": "10.7910/DVN/ABC123",
       "uc-berkeley-research-data": "10.6078/D1DEMO",
       "gsk": "NCT01234567", "regeneron": "NCT01234567", "monell": "12345678", "msk-cbioportal": "demo_study_2020",
       "wistar": "GSE12345", "crick": "10.25418/crick.35367037.v1", "janelia": "10.25378/janelia.23712957.v1",
       "us-research": "W2302501749", "genie": "12345678", "gnomad": "ENSG00000012048", "analyze-boston": "demo-dataset",
       "massgis": "d61fe64bd5824eb3a678294e419a2597", "open-data-philly": "demo-dataset", "dvrpc": "187163",
       "ut-dallas-theses": "9912345678", "tulane-theses": "9912345678", "umbc-scholarworks": "abcdef11-2222-3333-4444-555555555555",
       **{s["key"]: "ab12cd34" for s in NAMED if s.get("host") == "escholarship.org"},
       **dict.fromkeys(("ans-malacology", "harvard-mcz", "harvard-herbaria", "nybg-herbarium"), "865016301"),
       **dict.fromkeys(("nyc-open-data", "open-new-york", "new-jersey-open-data", "connecticut-open-data", "delaware-open-data",
                        "cambridge-open-data"), "abcd-1234")}


class Reply(io.BytesIO):
    """What a site sends back."""

    def __init__(self, body, status=200, **headers):
        super().__init__(json.dumps(body).encode())
        self.status, self.headers = status, {"content-type": "application/json", **headers}


def run(request, python=sys.executable):
    text = request if isinstance(request, str) else json.dumps(request)
    done = subprocess.run([python, "-I", "-B", str(SCRIPTS / "find.py")], input=text, capture_output=True, text=True,
                          timeout=30, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)["results"]


class Package(TestCase):
    def test_generated_files_match_checkout(self):
        with patch("sys.argv", ["claude_bundle.py", "--check"]):
            claude_bundle.marketplace_main("test", PLUGIN, claude_bundle.generate)

    def test_it_has_no_server_and_sends_nobody_to_another_app(self):
        for path in sorted(PLUGIN.rglob("*")):
            self.assertNotIn(path.suffix, (".js", ".mjs", ".cjs"), "Plugins need Python only")
            if path.suffix not in (".py", ".md") or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.relative_to(PLUGIN).as_posix()):
                for word in ("http.server", "socketserver", "serve_forever", "createServer", "chatgpt.site"):
                    self.assertNotIn(word, text)
                if path.suffix == ".md" and path.name != "README.md":
                    self.assertNotIn("Study Ledger", text)

    def test_every_other_plugin_is_covered_or_left_out_once(self):
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        entry, = (p for p in market if p["name"] == CONFIG["name"])  # One entry, for this edition only.
        self.assertEqual([entry], list(claude_bundle.catalog_entries()))
        self.assertEqual(entry["source"], "./claude/open-scholarship-finders-scripts")
        meta = json.loads((ROOT / entry["source"] / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual([entry[k] for k in ("name", "version", "displayName")], [meta[k] for k in ("name", "version", "displayName")])
        self.assertNotIn("./plugins/open-scholarship-finders", [p["source"] for p in market])
        places = [name for item in CONFIG["leftOut"] for name in item["plugins"]]
        left_out = len(places)
        places += [name for names in CONFIG["written"].values() for name in names]
        for item in CONFIG["skills"]:
            places += [Path(item["from"]).parts[2], *item.get("covers", ())]
        known = claude_bundle.sources(CONFIG)
        places += [s.get("plugin", "finder-for-" + s["key"]) for s in NAMED]
        places += [name for s in NAMED for name in s.get("wider", ())]
        places += known["aliases"]
        homepages = {path.parts[-3]: json.loads(path.read_text(encoding="utf-8"))["homepage"]
                     for path in (ROOT / "plugins/r1-campuses").glob("*/.claude-plugin/plugin.json")}
        self.assertEqual({url.rsplit("/", 1)[1] for url in homepages.values()}, {c["campus"] for c in claude_bundle.CAMPUSES()})
        self.assertEqual(len(homepages), len(known["universities"]))
        others = [p["name"] for p in market if p["name"] != CONFIG["name"]]
        self.assertEqual(sorted([*places, *homepages]), sorted(others))
        count = len(others) - left_out
        self.assertIn(f"holds the work of all {count} single plugins", self.readme())
        guide = (ROOT / "docs/plugins/CLAUDE-EDITIONS.md").read_text(encoding="utf-8")
        self.assertIn(f"holds the work of all {count} single plugins", guide)
        self.assertIn(f"/{PLUGIN.name}/README.md) | {CONFIG['description']} |", guide)
        self.assertIn(f"puts all {count} single plugins into one", (ROOT / "docs/plugins/README.md").read_text(encoding="utf-8"))

    def readme(self):
        return (PLUGIN / "README.md").read_text(encoding="utf-8")

    def test_files_stay_within_the_directory_limits(self):
        files = [p for p in PLUGIN.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        self.assertLessEqual(len(files), 512)
        self.assertFalse((PLUGIN / "bin").exists())
        self.assertFalse((PLUGIN / ".mcp.json").exists())
        # Claude Code knows a "network" field, but the directory's checklist does not name it. The README lists the sites.
        self.assertNotIn("network", json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8")))
        for path in files:
            with self.subTest(path.relative_to(PLUGIN)):
                self.assertLess(path.stat().st_size, 256 * 1024)
                if path.name != "icon.png":
                    text = path.read_text(encoding="utf-8")
                    if path.suffix in (".md", ".py"):
                        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.(?:com|org|net)|/Users/|/home/(?!case-information)")

    def test_readme_names_every_site_and_skill(self):
        readme = self.readme()
        self.assertTrue(readme.endswith("\n\n---\n\n" + NOTICE + "\n"))
        self.assertIn(CONFIG["description"], readme)
        self.assertIn(f"claude plugin install {CONFIG['name']}@osf-open-plugins", readme)
        for host in claude_bundle.hosts(CONFIG):
            self.assertEqual(readme.count(f"| `{host}` |"), 1, host)
        for folder in (PLUGIN / "skills").iterdir():
            self.assertEqual(readme.count(f"| `{folder.name}` |"), 1, folder.name)
        rows = [json.loads(line.rstrip(",")) for path in (PLUGIN / "skills/find-research/data").glob("repositories-*.json")
                for line in path.read_text(encoding="utf-8").splitlines()[1:-1]]
        searchable = sum(row[claude_bundle.COLUMNS.index("route")] != "Directory only" for row in rows)
        claim = (f"{len(NAMED)} named sources, {len(claude_bundle.CAMPUSES())} U.S. research universities "
                 f"and more than {searchable // 1000},000 repositories")
        self.assertIn(claim, readme)

    def test_skills_name_only_what_the_plugin_has(self):
        folders = {p.name for p in (PLUGIN / "skills").iterdir()}
        others = {Path(item["from"]).name for item in CONFIG["skills"]} - folders
        for home in (PLUGIN / "skills").iterdir():
            with self.subTest(home.name):
                text = (home / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(text.startswith(f"---\nname: {home.name}\ndescription: \"Use when "))
                text += "".join(p.read_text(encoding="utf-8") for p in home.glob("references/*.md"))
                self.assertNotRegex(text, r"(?i)chatgpt|codex|\bprivate (?:development )?beta\b|gateway tools|\bthis plugin's? (?:tool|server)")
                for path in re.findall(r"(?:scripts|references)/[\w.-]+\.(?:py|md)", text):
                    self.assertTrue((home / path).is_file(), path)
                for name in others:  # A copied skill has a new name here.
                    self.assertNotRegex(text, rf"`{name}`|the {name} (?:directory|folder|skill)")

    def test_guide_lists_every_named_source(self):
        text = (PLUGIN / "skills/find-research/SKILL.md").read_text(encoding="utf-8")
        table = text.split("## Named sources", 1)[1].split("## Actions", 1)[0]
        named = [key for row in re.findall(r"^\| (`.*?) \|", table, re.M) for key in re.findall(r"`([^`]+)`", row)]
        self.assertEqual(sorted(named), sorted(s["key"] for s in NAMED))


class Python(TestCase):
    """Claude runs the scripts with whatever Python it finds."""

    def test_an_old_python_gets_a_message_instead_of_a_syntax_error(self):
        ast.parse((SCRIPTS / "find.py").read_text(encoding="utf-8"), feature_version=(3, 8))
        for path in (PLUGIN / "skills").rglob("*.py"):
            with self.subTest(path.relative_to(PLUGIN)):
                ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 10))

    def test_every_finder_loads_on_the_oldest_python_here(self):
        found = [python for minor in range(10, sys.version_info.minor) for python in (
            shutil.which(f"python3.{minor}"),
            *glob.glob(os.environ.get("RUNNER_TOOL_CACHE", "/nowhere") + f"/Python/3.{minor}.*/*/bin/python3")) if python]
        if not found:
            self.skipTest("There is no older Python here.")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import find; "
                "print(len([find.dispatcher(k) for k in [*find.SOURCES, 'r1/duke-university']]))")
        done = subprocess.run([found[0], "-I", "-B", "-c", code, str(SCRIPTS)], capture_output=True, text=True, timeout=30)
        self.assertEqual((done.stdout.strip(), done.stderr), (str(len(NAMED) + 1), ""))
        self.assertEqual(run({"action": "sources", "query": "cape town"}, found[0])[0], 0)


class CommandLine(TestCase):
    def test_a_source_lookup_stays_on_the_device(self):
        code, (named, school, city) = run([{"action": "sources"}, {"action": "sources", "query": "Michigan State"},
                                           {"action": "sources", "query": "University of Cape Town", "country": "ZA"}])
        self.assertEqual(code, 0)
        self.assertEqual([s["source"] for s in named["result"]["sources"]], [s["key"] for s in NAMED])
        self.assertIn("r1/michigan-state-university", {u["source"] for u in school["result"]["universities"]})
        self.assertIn("S4306402101", {r["source"] for r in city["result"]["repositories"]})
        self.assertEqual(run({"action": "sources", "query": "MIT"})[1][0]["result"]["sources"], [])  # Not Smithsonian.

    def test_unusable_input_is_explained(self):
        cases = {"not json": "not JSON", "[]": "1 to 10", json.dumps([{"action": "sources"}] * 11): "1 to 10",
                 '{"action": "search", "source": "nowhere", "query": "x"}': "No source has the key",
                 '{"action": "search", "source": "osf", "query": "x"}': "review-osf-study",
                 '{"action": "cite", "source": "gsk", "id": "NCT01234567"}': "supports these actions: search, record",
                 '{"action": "search", "query": "x"}': "Name a source", '{"action": "sources", "country": "KE"}': "Add a query", '["x"]': "JSON object", " " * 70000: "64 KB"}
        for text, message in cases.items():
            with self.subTest(text[:60]):
                code, (result,) = run(text)
                self.assertEqual(code, 2)
                self.assertIn(message, result["error"])


class Offline(TestCase):
    """Load find.py afresh for each test. A substitute answers in place of every site.
    Time is simulated: only the scripts' own pauses move the clock."""

    def setUp(self):
        self.enterContext(patch.dict(sys.modules))
        self.enterContext(patch.object(sys, "path", [str(SCRIPTS), *sys.path]))
        # Some university sites are counted in a file. Each test starts without one.
        self.cache = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.cache)}))
        self.load()
        self.log, self.reply, self.waited = [], lambda url: None, 0

        def answer(_opener, request, *_args, **_kwargs):
            self.log.append((request.get_method(), request.full_url, self.waited))
            reply = self.reply(request.full_url)
            if reply is None:
                raise URLError("offline")
            return reply

        def wait(seconds):  # The pause between two requests, without the wait.
            self.waited += seconds

        async def wait_async(seconds):
            wait(seconds)
        self.enterContext(patch("urllib.request.OpenerDirector.open", answer))
        self.enterContext(patch("time.time", lambda: 1767225600 + self.waited))
        self.enterContext(patch("time.monotonic", lambda: 1000 + self.waited))
        self.enterContext(patch("time.sleep", wait))
        self.enterContext(patch("asyncio.sleep", wait_async))

    def load(self):
        """Start a new run of the script, which knows nothing of the last one."""
        for path in SCRIPTS.glob("*.py"):
            sys.modules.pop(path.stem, None)
        spec = importlib.util.spec_from_file_location("find", SCRIPTS / "find.py")
        self.find = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.find)

    @property
    def sent(self):
        return [url for _, url, _ in self.log]

    def gaps(self):
        """The seconds between each request and the one before it."""
        return [round(later - earlier, 2) for (_, _, earlier), (_, _, later) in pairwise(self.log)]

    def ask(self, *requests):
        self.log.clear()
        return asyncio.run(self.find.answer(list(requests)))


class Requests(Offline):
    def test_each_action_reaches_only_the_site_named_for_its_source(self):
        extra = {"cite": {"format": "bibtex"}, "draft": {"changes": {"title": "A new title"}}, "search": {"limit": 7},
                 "verify": {"name": "data.csv", "sha256": "0" * 64}}
        for key in [*self.find.SOURCES, "r1/duke-university", "finder-for-leiden", "bl.ucld"]:
            source = self.find.resolve(key)
            for action in self.find.actions(source):
                with self.subTest(source=key, action=action):
                    self.waited += 61  # eScholarship takes two requests a minute.
                    target = IDS.get(key, "10.5281/zenodo.1")
                    given = {"search": {"query": "coral"}, "compare": {"first": target, "second": target[:-1] + "9"}}
                    if key == "internet-archive" and action == "compare":
                        given["compare"] = {"id": target, "expected": [{"name": "data.csv", "size": 3}]}
                    result, = self.ask({"action": action, "source": key, "language": "es", **given.get(action, {"id": target}),
                                        **extra.get(action, {})})
                    # A request goes out only after the Finder accepts the arguments.
                    self.assertEqual({urlsplit(url).netloc for url in self.sent}, {source["host"]}, result)
                    self.assertIn("error", result)

    def test_each_source_pauses_between_requests(self):
        # Zenodo is left out. Its Finder goes by the limit that the site states in each answer.
        for key in [*(name for name in self.find.SOURCES if name != "zenodo"), "r1/duke-university", "finder-for-leiden", "bl.ucld"]:
            with self.subTest(source=key):
                self.waited += 61  # eScholarship takes two requests a minute.
                self.ask(*({"action": "search", "source": key, "query": query} for query in ("coral", "kelp", "algae")))
                times = [time for _, _, time in self.log]
                self.assertEqual(len(times), 2 if key.endswith("-escholarship") else 3)
                # Some Finders let two requests start together. The third then waits.
                gap = min(later - earlier for earlier, later in pairwise(times)) or times[2] - times[0]
                self.assertGreaterEqual(round(gap, 2), 1.1, times)

    def test_sources_on_one_site_take_turns(self):
        sites = {}
        for key in [*self.find.SOURCES, "r1/duke-university", "r1/michigan-state-university"]:
            sites.setdefault(self.find.resolve(key)["host"], []).append(key)
        shared = {host: keys for host, keys in sites.items() if len(keys) > 1 and host != "escholarship.org"}  # It has its own limit.
        self.assertLessEqual({"api.datacite.org", "api.openalex.org", "api.us.socrata.com"}, set(shared))
        for host, keys in shared.items():
            with self.subTest(site=host):
                self.assertLessEqual(len(keys), self.find.MAX_REQUESTS)
                self.ask(*({"action": "search", "source": key, "query": "coral"} for key in keys))
                self.assertEqual({urlsplit(url).netloc for url in self.sent}, {host})
                self.assertEqual(self.gaps(), [1.1] * (len(keys) - 1))

    def test_a_finder_that_sent_two_requests_together_is_followed_after_both(self):
        self.reply = lambda url: self.arxiv(unquote(url).split("/dois/", 1)[1].split("?")[0]) if "/dois/" in url else None
        self.ask({"action": "compare", "source": "arxiv", "first": "1706.03762", "second": "1706.03763"},
                 {"action": "search", "source": "pangaea", "query": "coral"},
                 {"action": "search", "source": "arxiv", "query": "coral"})
        self.assertEqual(self.gaps(), [0, 2.2, 1.1])

    def test_an_id_lookup_and_its_record_take_turns(self):
        # An OpenAlex ID needs no lookup, so its Finder goes at its own pace.
        self.ask(*({"action": "record", "source": "us-research", "id": rid} for rid in ("W43", "W44")))
        self.assertEqual(self.gaps(), [0])
        self.reply = lambda url: Reply({"id": "https://openalex.org/W42"}) if url.endswith("?select=id") else None
        self.ask(*[{"action": "record", "source": "us-research", "id": "10.1101/2020.02.07.937862"}] * 2)
        self.assertEqual(len(self.sent), 4)
        self.assertGreaterEqual(min(self.gaps()), 1.1)

    def test_different_sites_do_not_wait_for_each_other(self):
        self.ask(*({"action": "search", "source": key, "query": "coral"} for key in ("arxiv", "figshare", "osti", "dryad", "gsk")))
        self.assertEqual(self.gaps(), [0] * 4)

    def test_science_and_campus_finders_explain_errors_in_the_chosen_language(self):
        for source in ("osti", "yale-dataverse", "ucla-dataverse", "northwestern-prism"):
            with self.subTest(source):
                english, french = self.ask(*({"action": "search", "source": source, "query": "https://example.org", "language": language}
                                             for language in ("en", "fr")))
                self.assertIn("Use public keywords", english["error"])
                self.assertIn("mots-clés publics", french["error"])
        self.assertEqual(self.sent, [])

    @staticmethod
    def arxiv(doi):
        return Reply({"data": {"id": doi, "type": "dois", "attributes": {
            "doi": doi, "state": "findable", "titles": [{"title": "A paper"}], "creators": [{"name": "Lee, Kim"}],
            "publisher": "arXiv", "publicationYear": 2017, "types": {"resourceTypeGeneral": "Preprint"}, "version": "7"},
            "relationships": {"client": {"data": {"id": "arxiv.content", "type": "clients"}}}}})

    def test_arxiv_accepts_what_people_copy(self):
        doi = "10.48550/arxiv.1706.03762"
        self.reply = lambda url: self.arxiv(doi)
        for given in "1706.03762", "arXiv:1706.03762v5", "https://arxiv.org/abs/1706.03762v2", "https://arxiv.org/pdf/1706.03762.pdf", doi:
            with self.subTest(given):
                result, = self.ask({"action": "record", "source": "arxiv", "id": given, "refresh": True})
                self.assertEqual(result["result"]["record"]["title"], "A paper", result)
                self.assertIn(doi, unquote(self.sent[0]))

    def test_a_doi_or_pmc_number_finds_the_index_record(self):
        paper = {"id": "https://openalex.org/W42"}
        self.reply = lambda url: Reply(paper) if "select=id" in url and "/works/" in url else None
        for source, given, path in (("biorxiv", "https://doi.org/10.1101/2020.02.07.937862", "/works/doi:10.1101/2020.02.07.937862"),
                                    ("pubmed-central", "pmc4792175", "/works/pmcid:PMC4792175")):
            with self.subTest(source):
                self.ask({"action": "record", "source": source, "id": given})
                self.assertEqual(urlsplit(self.sent[0]).path, path)
                self.assertIn("W42", self.sent[1])

    def test_a_broken_answer_does_not_lose_the_others(self):
        self.reply = lambda url: Reply({"unexpected": []}) if "openalex" in url else None
        broken, other = self.ask({"action": "record", "source": "biorxiv", "id": "10.1101/2020.02.07.937862"},
                                 {"action": "search", "source": "osti", "query": "coral"})
        self.assertIn("No record was confirmed", broken["error"])
        self.assertIn("error", other)
        self.assertEqual({urlsplit(url).netloc for url in self.sent}, {"api.openalex.org", "www.osti.gov"})

    def test_a_limited_site_gets_no_further_request(self):
        self.reply = lambda url: Reply({}, 429, **{"retry-after": "30"}) if "figshare" in url else None
        first, second, other = self.ask(*({"action": "search", "source": s, "query": "coral"} for s in ("figshare", "figshare", "osti")))
        self.assertEqual((first["retryAfter"], second["retryAfter"]), ("30", "30"))
        self.assertIn("Not sent", second["error"])
        self.assertNotIn("retryAfter", other)
        self.assertEqual(sorted(urlsplit(url).netloc for url in self.sent), ["api.figshare.com", "www.osti.gov"])

    def test_counted_matches_that_never_arrive_are_an_error(self):
        self.reply = lambda url: Reply({"data": [], "meta": {"total": 1}})
        one, past = self.ask({"action": "search", "source": "r1/duke-university", "query": "coral"},
                             {"action": "search", "source": "r1/duke-university", "query": "coral", "page": 2})
        self.assertIn("counted 1 matches but sent none", one["error"])
        self.assertEqual(past["result"]["records"], [])
        self.reply = lambda url: Reply({"data": [], "meta": {"total": 0}})
        empty, = self.ask({"action": "search", "source": "arxiv", "query": "coral"})
        self.assertEqual(empty["result"]["count"], 0)
