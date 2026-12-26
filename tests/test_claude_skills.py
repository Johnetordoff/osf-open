"""Check the Claude packages that are a skill with no server. No network: lookups use substitutes."""
import email.message
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from openosf.policy import CONTENT_STOP
from scripts import repository_finders

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/claude-skills"
NOTICE = json.loads((ROOT / "docs/finders/footer.json").read_text(encoding="utf-8"))["en"]
PACKAGES = sorted(p for p in SKILLS.iterdir() if p.is_dir())


def skill(package):
    (found,) = (SKILLS / package / "skills").iterdir()
    return found


def load(package, script):
    """Import one skill script under its own name. Its helper modules load beside it."""
    path = skill(package) / "scripts" / script
    sys.path.insert(0, str(path.parent))
    try:
        for name in ("records", "product"):
            sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location("skill_" + re.sub(r"\W", "_", package + script), path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(path.parent))


def run(package, script, *args, stdin=None):
    done = subprocess.run([sys.executable, "-I", "-B", str(skill(package) / "scripts" / script), *map(str, args)],
                          input=stdin, capture_output=True, text=True, timeout=20, encoding="utf-8")
    return done.returncode, json.loads(done.stdout) if done.stdout.startswith("{") else done.stdout + done.stderr


def refused(url, code, retry=None):
    headers = email.message.Message()
    if retry:
        headers["Retry-After"] = retry
    return HTTPError(url, code, "refused", headers, None)


class Packages(TestCase):
    def test_each_package_is_complete_and_listed(self):
        guide = (ROOT / "docs/plugins/CLAUDE-EDITIONS.md").read_text(encoding="utf-8")
        titles = json.loads((ROOT / "plugin-index/titles.json").read_text(encoding="utf-8"))
        listed = {e["name"]: e for e in repository_finders.source_entries()}
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        for name, entry in listed.items():
            with self.subTest(name):
                self.assertIn(entry, market)
                self.assertEqual(guide.count(f"| [{titles[name]}]({entry['source'].replace('./', '../../', 1)}/README.md) "
                                             f"| {entry['description']} |"), 1)
        self.assertEqual(len(listed), len(PACKAGES) + len(repository_finders.SOURCE_FINDERS))
        for folder in PACKAGES:
            with self.subTest(folder.name):
                meta = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
                self.assertEqual(meta["name"], folder.name)
                self.assertEqual((folder / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
                self.assertFalse((folder / ".mcp.json").exists())
                readme = (folder / "README.md").read_text(encoding="utf-8")
                self.assertIn(meta["description"], readme)
                self.assertIn(f"claude plugin install {folder.name}@osf-open-plugins", readme)
                self.assertTrue(readme.endswith("\n\n---\n\n" + NOTICE + "\n"))

    def test_skills_name_only_files_and_tools_they_have(self):
        for folder in PACKAGES:
            home = skill(folder.name)
            text = (home / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(folder.name):
                self.assertTrue(text.startswith(f"---\nname: {home.name}\ndescription: \"Use when "))
                everything = text + "".join(p.read_text(encoding="utf-8") for p in home.glob("references/*.md"))
                self.assertNotRegex(everything, r"(?i)chatgpt|codex|\bprivate (?:development )?beta\b|gateway tools")
                for path in re.findall(r"(?:scripts|references)/[\w.-]+\.(?:py|md)", everything):
                    self.assertTrue((home / path).is_file(), path)
                used = {p.name for p in home.glob("scripts/*.py")}
                named = set(re.findall(r"scripts/([\w-]+\.py)", everything))
                self.assertLessEqual(named, used)
                self.assertLessEqual(used - named, {"records.py", "product.py"})  # Imported by run.py.
                hosts = set(json.loads((folder / ".claude-plugin/plugin.json").read_text()).get("network", {}).get("hosts", []))
                called = set(re.findall(r"https://(api\.[a-z0-9.]+)", "".join(p.read_text(encoding="utf-8") for p in home.glob("scripts/*.py"))))
                self.assertLessEqual(hosts, called)

    def test_no_private_contact_details_or_local_paths(self):
        for path in SKILLS.rglob("*"):
            if path.suffix in (".md", ".json", ".py"):
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.(?:com|org|net)|/Users/|/home/(?!case-information)", str(path))


class Evidence(TestCase):
    @staticmethod
    def crossref(doi, **extra):
        return {"status": "ok", "message-type": "work", "message": dict(
            {"DOI": doi, "title": ["Title of " + doi], "type": "journal-article", "publisher": "Test Press",
             "author": [{"given": "Kim", "family": "Lee"}], "published": {"date-parts": [[2020, 5, 1]]}}, **extra)}

    def test_retractions_keep_order_separate_notices_and_stop_on_a_limit(self):
        check = load("finder-for-retractions", "check.py")
        works = {"10.1000/article": self.crossref("10.1000/article", **{"updated-by": [
                     {"DOI": "10.1000/notice", "type": "retraction", "source": "publisher"}]}),
                 "10.1000/notice": self.crossref("10.1000/notice", **{"update-to": [{"DOI": "10.1000/article", "type": "retraction"}]}),
                 "10.1000/clean": self.crossref("10.1000/clean")}
        calls = []

        def lookup(doi):
            calls.append(doi)
            if doi not in works:
                raise refused(doi, 429, "60")
            return json.dumps(works[doi]).encode()
        report = check.check(["10.1000/article", "https://doi.org/10.1000/NOTICE", None, "doi:10.1000/article", "10.1000/clean",
                              "10.1000/limited", "10.1000/later"], lookup, lambda _seconds: None)
        self.assertEqual([r["status"] for r in report["results"]],
                         ["retraction", "notice", "unverified", "retraction", "no-linked-notice", "unverified", "unverified"])
        self.assertEqual((report["hold"]["retry_after_seconds"], calls[-1]), (60, "10.1000/limited"))
        self.assertEqual(report["results"][0]["received"][0]["url"], "https://doi.org/10.1000/notice")

    def test_materials_checklist(self):
        found = load("finder-for-missing-data-code", "extract.py").candidates(
            "Data: https://doi.org/10.5061/dryad.x1. Code at https://github.com/Lab/Code, see also 10.1000/abc(1")
        self.assertEqual(found["candidate_identifiers"], ["10.5061/dryad.x1", "lab/code"])
        self.assertEqual(found["ambiguous"], 1)
        run_py = load("finder-for-missing-data-code", "run.py")
        data = {"data": {"type": "dois", "id": "10.5061/dryad.x1", "attributes": {
            "doi": "10.5061/dryad.x1", "state": "findable", "titles": [{"title": "Field data"}], "publicationYear": 2021,
            "types": {"resourceTypeGeneral": "Dataset"}, "creators": [{"name": "Lee"}], "publisher": "Dryad"}}}

        def fetch(url):
            if "datacite" in url:
                return json.dumps(data).encode()
            raise refused(url, 404)
        rows = run_py.collect([{"source": "datacite", "id": "10.5061/dryad.x1", "role": "data"},
                               {"source": "github", "id": "lab/code", "role": "code"}, {"role": "supplement"},
                               {"source": "datacite", "id": "10.5061/dryad.x1", "role": "code"}], fetch, lambda _s: None)
        self.assertEqual(rows["calls"], 2)
        self.assertEqual([c["outcome"] for c in run_py.report(rows["items"])["checklist"]],
                         ["metadata-found", "unresolved-link", "unverified", "check-kind"])

    def test_materials_are_read_the_way_papers_print_them(self):
        candidates = load("finder-for-missing-data-code", "extract.py").candidates
        for passage, expected in (
                ("Data are in Dryad (https://doi.org/10.5061/dryad.x1) and code is on GitHub (https://github.com/lab/code).",
                 ["10.5061/dryad.x1", "lab/code"]),
                ("Data [doi: 10.5281/zenodo.123456], \"https://doi.org/10.5281/zenodo.123457\"",
                 ["10.5281/zenodo.123456", "10.5281/zenodo.123457"]),
                ("http://dx.doi.org/10.5061/dryad.x1; www.github.com/lab/code/tree/v1.0", ["10.5061/dryad.x1", "lab/code"]),
                ("See (https://doi.org/10.1016/S0140-6736(97)11096-0).", ["10.1016/s0140-6736(97)11096-0"]),
                ("数据见（https://doi.org/10.5061/dryad.x1）。", ["10.5061/dryad.x1"]),
                ("Mail jane@github.com/ or read section 110.1234/5", [])):
            with self.subTest(passage):
                self.assertEqual(candidates(passage)["candidate_identifiers"], expected)
        links = "Data: https://zenodo.org/records/123456, https://datadryad.org/dataset/doi:10.5061/dryad.x1 and https://doi.org/10.1000/a"
        self.assertEqual(candidates(links)["other_links"], 1)

    def test_one_incomplete_record_does_not_stop_the_batch(self):
        for package in ("finder-for-missing-data-code", "finder-for-reuse-rights", "finder-for-study-families"):
            with self.subTest(package):
                works = {"10.1000/untitled": self.crossref("10.1000/untitled", title=[]), "10.1000/good": self.crossref("10.1000/good")}
                rows = load(package, "run.py").collect(
                    [{"source": "crossref", "id": i} for i in works],
                    lambda url: json.dumps(works[url.split("/works/")[1]]).encode(), lambda _s: None)
                self.assertEqual([i["state"] for i in rows["items"]], ["unverified", "matched"])
                self.assertEqual(rows["holds"], {})

    def test_reuse_rights_draft_credit_only_for_one_clear_license(self):
        run_py = load("finder-for-reuse-rights", "run.py")
        cc = {"URL": "https://creativecommons.org/licenses/by-nc/4.0/", "content-version": "vor", "start": {"date-parts": [[2020, 1, 1]]}}
        works = {"10.1000/a": self.crossref("10.1000/a", license=[cc]),
                 "10.1000/b": self.crossref("10.1000/b", license=[cc, dict(cc, URL="https://example.invalid/terms")]),
                 "10.1000/c": self.crossref("10.1000/c")}
        items = [{"source": "crossref", "id": i, "purpose": "commercial", "part": part}
                 for i, part in (("10.1000/a", "whole"), ("10.1000/a", "figure"), ("10.1000/b", "whole"), ("10.1000/c", "whole"))]
        rows = run_py.collect(items, lambda url: json.dumps(works[url.split("/works/")[1]]).encode(), lambda _s: None)
        report = run_py.report(rows["items"])["items"]
        self.assertEqual([r["state"] for r in report], ["license-indicated", "check-item-credit", "manual-review", "no-terms-found"])
        self.assertIn("CC BY-NC 4.0 (vor)", report[0]["attribution_draft"])
        self.assertTrue(any("noncommercial" in c for c in report[0]["checks"]))
        self.assertNotIn("attribution_draft", report[1])

    def test_a_license_with_no_stated_version_still_drafts_credit(self):
        run_py = load("finder-for-reuse-rights", "run.py")
        work = self.crossref("10.1000/a", license=[{"URL": "https://creativecommons.org/licenses/by/4.0/", "content-version": "unspecified",
                                                    "start": {"date-parts": [[2007, 3, 21]]}}])
        rows = run_py.collect([{"source": "crossref", "id": "10.1000/a", "purpose": "share"}],
                              lambda url: json.dumps(work).encode(), lambda _s: None)
        (item,) = run_py.report(rows["items"])["items"]
        self.assertEqual(item["state"], "license-indicated")
        self.assertIn("CC BY 4.0 (version not stated)", item["attribution_draft"])
        self.assertTrue(any("which version" in c for c in item["checks"]))

    def test_study_families_link_versions_and_shared_trials(self):
        run_py = load("finder-for-study-families", "run.py")
        trial = [{"clinical-trial-number": "nct01234567"}]
        works = {"10.1000/pre": self.crossref("10.1000/pre", relation={"is-preprint-of": [{"id-type": "doi", "id": "10.1000/art"}]},
                                              **{"clinical-trial-number": trial}),
                 "10.1000/art": self.crossref("10.1000/art", relation={"has-preprint": [{"id-type": "doi", "id": "10.1000/pre"}]},
                                              **{"clinical-trial-number": trial})}
        rows = run_py.collect([{"source": "crossref", "id": i} for i in ("10.1000/pre", "10.1000/art", "10.1000/pre")],
                              lambda url: json.dumps(works[url.split("/works/")[1]]).encode(), lambda _s: None)
        report = run_py.report(rows["items"])
        self.assertEqual([(e["left"], e["relation"], e["right"], e["both_records_checked"]) for e in report["relationships"]],
                         [("10.1000/pre", "preprint-of", "10.1000/art", True)])
        self.assertEqual(report["shared_trial_ids"], [{"registry": "NCT01234567", "reports": ["10.1000/art", "10.1000/pre"]}])
        self.assertEqual(report["duplicate_doi_positions"], [[1, 3]])

    def test_title_screens_use_the_chosen_language_and_exact_references(self):
        def page(*titles):
            return {"status": "ok", "message-type": "work-list", "message": {"items": [
                {"DOI": f"10.1000/{i}", "title": [t]} for i, t in enumerate(titles)]}}
        negative = load("finder-for-negative-results", "run.py")
        sent = []

        def get(url, data):
            sent.append(parse_qs(urlsplit(url).query)["query.title"][0])
            return json.dumps(page("No association between A and B", "Publication bias and null results", "Unrelated")).encode()
        result = negative.execute({"topic": "sleep", "phrase": "no association"}, get, "fr")["result"]
        self.assertEqual(sent, ["sleep absence d'association"])
        self.assertEqual([c["screen_as"] for c in result["candidates"]], ["needs outcome review", "possible discussion or methods"])
        replications = load("finder-for-replications", "run.py")
        work = self.crossref("10.1000/rep", reference=[{"DOI": "10.1000/original"}])
        for original, expected in (("10.1000/original", True), ("10.1000/other", False)):
            found = replications.execute({"doi": "10.1000/rep", "original": original}, lambda url, data: json.dumps(work).encode())
            self.assertIs(found["result"]["cites_selected_doi"], expected)
        self.assertEqual(replications.execute({"topic": "x"}, get)["status"], "unverified")

    def test_title_screens_catch_everyday_wording(self):
        def screen(package, topic, *titles):
            page = {"status": "ok", "message-type": "work-list", "message": {"items": [
                {"DOI": f"10.1000/{i}", "title": [t]} for i, t in enumerate(titles)]}}
            return load(package, "run.py").execute({"topic": topic}, lambda *_: json.dumps(page).encode())["result"]["candidates"]
        repeats = screen("finder-for-replications", "Alzheimer’s disease", "Hepatitis B virus replication", "Failure to replicate",
                         "Replicability of experiments", "Replication of a genome-wide association study", "Unrelated")
        self.assertEqual([c["title"] for c in repeats], ["Failure to replicate", "Replicability of experiments",
                                                         "Replication of a genome-wide association study", "Hepatitis B virus replication"])
        self.assertEqual([c["screen_as"].split()[0] for c in repeats], ["needs", "needs", "needs", "possible"])
        nulls = screen("finder-for-negative-results", "vitamin D fractures", "Interpreting “Null” Results",
                       "Vitamin D supplementation does not prevent fractures", "Calcium-Vitamin D Trial Results Null, But Still Intriguing",
                       "HER2-negative results", "Vitamin D and fractures")
        self.assertEqual([(c["doi"], c["topic_in_title"]) for c in nulls], [("10.1000/1", True), ("10.1000/2", True), ("10.1000/0", False)])

    def test_exact_checks_accept_the_usual_doi_forms(self):
        for package in ("finder-for-replications", "finder-for-negative-results", "finder-for-research-conflicts"):
            ident = load(package, "run.py").ident
            for form in ("10.1000/abc", "doi:10.1000/abc", "https://doi.org/10.1000/ABC", "http://dx.doi.org/10.1000/abc"):
                self.assertEqual(ident(form), "10.1000/abc", (package, form))
            self.assertEqual(ident("https://example.org/10.1000/abc"), "")

    def test_conflicts_funding_and_continuity(self):
        conflicts = load("finder-for-research-conflicts", "run.py")
        offline = conflicts.execute({"funding": ["Example  Foundation"], "interests": ["example foundation"]},
                                    lambda *_: self.fail("unexpected request"))
        self.assertEqual(offline["result"]["matching_names"], [{"organization": "example foundation", "fields": ["funding", "interests"]}])
        self.assertEqual((offline["requests"], offline["result"]["missing_evidence"]), (0, ["affiliations"]))

        funding = load("finder-for-research-funding", "run.py")
        hits = [{"id": 1, "title": "Later", "closeDate": "01/01/2999", "oppStatus": "posted", "agencyName": "ED"},
                {"id": 2, "title": "No date", "oppStatus": "posted"}, {"id": 3, "title": "Sooner", "closeDate": "01/01/2998", "oppStatus": "posted"},
                {"id": 4, "title": "Past", "closeDate": "01/01/2001", "oppStatus": "posted"}]

        def grants(url, data):
            self.assertEqual((url, json.loads(data)), ("https://api.grants.gov/v1/api/search2",
                                                       {"keyword": "education", "oppStatuses": "posted", "rows": 10}))
            return json.dumps({"errorcode": 0, "data": {"oppHits": hits}}).encode()
        found = funding.execute({"topic": "education", "applicant": "university"}, grants)["result"]
        self.assertEqual([c["title"] for c in found["candidates"]], ["Sooner", "Later", "No date"])
        self.assertEqual((found["candidates"][-1]["deadline_check"], found["eligible"]), ("deadline unknown", None))

        continuity = load("finder-for-research-continuity", "run.py")
        plan = continuity.execute({"assets": [
            {"type": "code", "institutional": False, "backup": True, "successor": True, "export_allowed": True, "persistent_id": True},
            {"type": "data", "access_ends": str(continuity.TODAY), "backup": False}]}, lambda *_: self.fail("unexpected request"))
        self.assertEqual([(a["position"], a["priority"]) for a in plan["result"]["plan"]], [(2, "urgent"), (1, "reconfirm")])


class Courts(TestCase):
    def test_every_edition_finds_and_routes_its_own_entries(self):
        expected = {"court-atlas": 277, "finder-for-us-federal-courts": 202, "finder-for-us-state-courts": 56,
                    "finder-for-us-specialty-courts": 19, "finder-for-us-court-federal-scotus": 1, "finder-for-us-court-govinfo-ca2": 1}
        full = {r["id"]: r for r in json.loads((skill("court-atlas") / "scripts/court-catalog.json").read_text(encoding="utf-8"))}
        for package, count in expected.items():
            with self.subTest(package):
                rows = json.loads((skill(package) / "scripts/court-catalog.json").read_text(encoding="utf-8"))
                self.assertEqual((len(rows), len({r["id"] for r in rows})), (count, count))
                self.assertEqual([r for r in rows if full[r["id"]] != r], [])
                self.assertTrue(all(r[k].startswith("https://") for r in rows for k in ("source_url", "evidence_url")))
                text = (skill(package) / "SKILL.md").read_text(encoding="utf-8")
                for operation, key in re.findall(r'court_finder\.py (lookup|route) "([^"]+)"', text):
                    status, reply = run(package, "court_finder.py", operation, key)
                    self.assertEqual((status, bool(reply["data"])), (0, True), key)
                query = re.search(r'court_finder\.py search "([^"]*)"', text).group(1)
                self.assertGreater(run(package, "court_finder.py", "search", query)[1]["data"]["total"], 0)
                for language in ("ar", "zh", "fr", "ru", "es"):
                    self.assertNotEqual(run(package, "court_finder.py", "--language", language, "search", query)[1]["notice"],
                                        run(package, "court_finder.py", "search", query)[1]["notice"])

    def test_courts_are_found_by_the_names_people_write(self):
        for name, key in (("EDNY", "nyed"), ("S.D.N.Y.", "nysd"), ("N.D. Cal.", "cand"), ("E.D. Pa.", "paed"), ("D. Mass.", "mad"),
                          ("D.D.C.", "dcd"), ("N.D. W. Va.", "wvnd"), ("D. Guam", "gud"), ("Bankr. D. Del.", "deb"),
                          ("SDNY bankruptcy", "nysb"), ("2d Cir.", "ca2"), ("9th Cir.", "ca9"), ("D.C. Cir.", "caDC"),
                          ("Fed. Cir.", "ca13"), ("U.S. Court of Appeals for the Second Circuit", "ca2"), ("U.S. Tax Court", "tc")):
            with self.subTest(name):
                found = run("court-atlas", "court_finder.py", "search", name)[1]["data"]["records"]
                self.assertEqual([r["id"] for r in found], ["govinfo:" + key])
        self.assertEqual(run("court-atlas", "court_finder.py", "search", "SDNY", "--kind", "bankruptcy_scope")[1]["data"]["total"], 0)

    def test_each_federal_court_links_to_its_own_opinions_or_site(self):
        rows = json.loads((skill("court-atlas") / "scripts/court-catalog.json").read_text(encoding="utf-8"))
        federal = [r for r in rows if r["govinfo_code"]]
        self.assertEqual(sum(r["rss_index_listed"] == "listed" for r in federal), 168)
        for r in federal:
            with self.subTest(r["id"]):
                self.assertRegex(r["court_url"], r"^https?://www\.[a-z0-9]+(?:\.uscourts)?\.gov")
                page = "https://www.govinfo.gov/app/collection/uscourts/"
                pages = [u for u in (r["source_url"], r.get("govinfo_url", "")) if u.startswith(page)]
                self.assertEqual([p.rsplit("/", 1)[1] for p in pages], [r["govinfo_code"]] * (r["rss_index_listed"] == "listed"))

    def test_feed_import_accepts_only_the_chosen_court(self):
        link = "https://www.govinfo.gov/app/details/USCOURTS-meb-2_10-ap-02064/USCOURTS-meb-2_10-ap-02064-0"
        feed = ("<rss><channel><item><title>Private v. Caption</title><link>{0}</link></item>"
                "<item><link>https://example.invalid/USCOURTS-meb-1/USCOURTS-meb-1-0</link></item></channel></rss>").format(link)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.xml"
            path.write_text(feed)
            status, reply = run("finder-for-us-federal-courts", "court_finder.py", "import-feed", "govinfo:meb", path)
            self.assertEqual((status, [r["source_url"] for r in reply["data"]]), (0, [link]))
            self.assertNotIn("Caption", json.dumps(reply))
            path.write_text('<!DOCTYPE rss [<!ENTITY x "y">]>' + feed)
            self.assertEqual(run("finder-for-us-federal-courts", "court_finder.py", "import-feed", "govinfo:meb", path)[0], 2)


class LocalTools(TestCase):
    def test_detectable_change_allows_for_rounding(self):
        pairs = [{"sem": "2.1", "mdc": "5.8"}, {"sem": "2.10", "mdc": "6.40", "label": "Table 2"}]
        status, reply = run("methodical-paper-review", "audit_mdc.py", stdin=json.dumps(pairs))
        self.assertEqual((status, [p["result"] for p in reply["pairs"]]), (0, ["compatible with rounding", "discrepancy to recheck"]))
        self.assertEqual(run("methodical-paper-review", "audit_mdc.py", stdin='[{"sem": 2.1, "mdc": "5.8"}]')[0], 2)

    def test_osf_draft_edits_apply_and_undo(self):
        with TemporaryDirectory() as tmp:
            draft, changes = Path(tmp) / "draft.json", Path(tmp) / "changes.json"
            draft.write_text(json.dumps({"title": "Old", "tags": ["a"]}))
            changes.write_text(json.dumps({"title": "Nouveau café", "tags": ["a"]}))
            status, reply = run("osf-open-editor", "edit_draft.py", "preview", draft, changes)
            self.assertEqual((status, reply["status"], reply["osf_changed"]), (0, "preview only", False))
            self.assertEqual(reply["changes"], [{"field": "title", "before": "Old", "after": "Nouveau café", "new_field": False}])
            self.assertEqual(json.loads(draft.read_text())["title"], "Old")
            run("osf-open-editor", "edit_draft.py", "apply", draft, changes)
            self.assertEqual(json.loads(draft.read_text(encoding="utf-8"))["title"], "Nouveau café")
            self.assertEqual(run("osf-open-editor", "edit_draft.py", "undo", draft)[1]["undo_steps_left"], 0)
            self.assertEqual(json.loads(draft.read_text()), {"title": "Old", "tags": ["a"]})
            self.assertEqual(run("osf-open-editor", "edit_draft.py", "undo", draft)[0], 1)

    def test_osf_editor_names_the_day_projects_become_read_only(self):
        day = f"February {CONTENT_STOP.day}, {CONTENT_STOP.year}"
        self.assertEqual(CONTENT_STOP.month, 2)
        for text in (skill("osf-open-editor") / "SKILL.md", SKILLS / "osf-open-editor/README.md"):
            self.assertIn(day, text.read_text(encoding="utf-8"))

    def test_archive_package_has_a_manifest_and_never_overwrites(self):
        name = "editor-publisher-for-internet-archive"
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "data.csv").write_text("a,b\n1,2\n")
            (tmp / "meta.json").write_text(json.dumps({"identifier": "sample-item-v1", "title": "Sample"}))
            args = ("--metadata", tmp / "meta.json", "--out", tmp / "out", "--mode", "snapshot", tmp / "data.csv")
            status, reply = run(name, "build_package.py", *args)
            self.assertEqual((status, reply["missing_required"]), (0, ["mediatype", "creator", "description", "rights"]))
            manifest = json.loads((tmp / "out/research-manifest.json").read_text())
            self.assertEqual((manifest["files"][0]["bytes"], len(manifest["files"][0]["sha256"])), (8, 64))
            self.assertEqual(run(name, "build_package.py", *args)[0], 2)  # The folder already exists.
            (tmp / "link.csv").symlink_to(tmp / "data.csv")
            status, reply = run(name, "build_package.py", "--metadata", tmp / "meta.json", "--out", tmp / "out2", tmp / "link.csv")
            self.assertEqual((status, (tmp / "out2").exists()), (2, False))
