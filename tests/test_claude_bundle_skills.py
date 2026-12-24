"""Check the funding and translation scripts of Open Scholarship Finders with made-up records. No network."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlsplit

from scripts import claude_bundle

SKILLS = claude_bundle.OUTPUT / "skills"
NIH, NSF, NHLBI, PRIVATE = "F4320332161", "F4320306076", "F4320337338", "F1"
DOI = "10.1234/demo.1"


class Skill(TestCase):
    """Load a skill's script afresh for each test. self.pages answers in place of every site."""
    folder = script = ""

    def setUp(self):
        self.enterContext(patch.dict(sys.modules))
        self.enterContext(patch.object(sys, "path", [str(SKILLS / self.folder / "scripts"), *sys.path]))
        sys.modules.pop("web", None)
        spec = importlib.util.spec_from_file_location("skill_script", SKILLS / self.folder / "scripts" / self.script)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.sent, self.pages = [], {}

        def answer(_opener, request, *_args, **_kwargs):
            url = request.full_url
            self.sent.append(url)
            page = next((page for start, page in self.pages.items() if url.startswith(start)), URLError("offline"))
            if isinstance(page, int):
                raise HTTPError(url, page, "", {"retry-after": "30"}, None)
            if isinstance(page, Exception):
                raise page
            return io.BytesIO(page if isinstance(page, bytes) else json.dumps(page).encode())
        self.enterContext(patch("urllib.request.OpenerDirector.open", answer))
        self.enterContext(patch("time.sleep"))

    def ask(self, *requests):
        """What the script prints for these requests."""
        actions, printed = {}, io.BytesIO()
        with patch.object(self.module.web, "main", actions.update):
            source = (SKILLS / self.folder / "scripts" / self.script).read_text(encoding="utf-8")
            exec(source.split('if __name__ == "__main__":\n    sys.exit(')[1].rstrip()[:-1], vars(self.module))
        given = type("In", (), {"buffer": io.BytesIO(json.dumps(requests).encode())})
        shown = type("Out", (), {"buffer": printed})
        with patch.object(sys, "stdin", given), patch.object(sys, "stdout", shown):
            self.code = self.module.web.main(actions)
        return json.loads(printed.getvalue())["results"]

    def result(self, **request):
        found, = self.ask(request)
        self.assertIn("result", found, found)
        return found["result"]

    def error(self, **request):
        found, = self.ask(request)
        self.assertIn("error", found, found)
        self.assertEqual(self.code, 2)
        return found["error"]


def funder(key, name):
    return {"id": "https://openalex.org/" + key, "display_name": name}


def award(number, key, name):
    return {"id": "https://openalex.org/G" + number, "display_name": None, "funder_award_id": number,
            "funder_id": "https://openalex.org/" + key, "funder_display_name": name}


WORK = {"id": "https://openalex.org/W1", "doi": "https://doi.org/" + DOI, "display_name": "A demo paper", "publication_year": 2024,
        "type": "article", "is_retracted": False, "funders": [funder(NIH, "National Institutes of Health"), funder(PRIVATE, "Demo Fund")],
        "awards": [award("R01HL000001", NHLBI, "National Heart, Lung, and Blood Institute")]}


class Funding(Skill):
    folder, script = "trace-us-funding", "funding.py"

    def test_a_paper_keeps_public_and_other_funders_apart(self):
        self.pages = {"https://api.openalex.org/works/doi:": WORK, "https://api.crossref.org/works/": {"message": {"funder": [
            {"DOI": "10.13039/100000050", "name": "NHLBI", "award": ["R01 HL000001", "HL000002"]}, {"name": "Demo Fund"}]}}}
        found = self.result(action="check_paper", doi="https://doi.org/" + DOI.upper())
        by_code = {f["code"]: f for f in found["usPublicFunders"]}
        self.assertEqual(set(by_code), {"NIH", "NHLBI"})
        self.assertEqual(by_code["NHLBI"]["awards"], ["R01HL000001", "HL000002"])  # One spelling of the same number.
        self.assertEqual(by_code["NHLBI"]["namedIn"], ["OpenAlex", "Crossref"])
        self.assertEqual([(f["name"], f["namedIn"]) for f in found["otherFunders"]], [("Demo Fund", ["OpenAlex", "Crossref"])])
        self.assertEqual({urlsplit(url).netloc for url in self.sent}, {"api.openalex.org", "api.crossref.org"})

    def test_missing_funders_are_unknown_and_a_failed_site_is_named(self):
        self.pages = {"https://api.openalex.org/works/doi:": dict(WORK, funders=[], awards=[]), "https://api.crossref.org/": 429}
        found = self.result(action="check_paper", doi=DOI)
        self.assertIn("leaves the funding unknown", found["note"])
        self.assertIn("Try again after 30", found["notChecked"]["Crossref"])
        self.pages = {"https://api.openalex.org/": 404, "https://api.crossref.org/": 404}
        self.module.web.limited.clear()
        self.assertIn("No record of this DOI", self.error(action="check_paper", doi=DOI))

    def test_an_award_keeps_official_records_apart_from_what_papers_say(self):
        def listed(key, provenance, papers, **more):
            return {"id": "https://openalex.org/G" + key, "funder_award_id": "R01HL000001", "funder": funder(key, "As written"),
                    "provenance": provenance, "funded_outputs_count": papers, **more}
        self.pages = {"https://api.openalex.org/awards?": {"results": [
            listed(NHLBI, "nih_exporter", 9, display_name="A demo award", amount=5, currency="USD"),
            listed(NSF, "crossref_work_funders", 3), listed(PRIVATE, "europepmc_work_funders", 4)]},
            "https://api.openalex.org/works?": {"meta": {"count": 30}, "results": [WORK]}}
        found = self.result(action="trace_award", number="5R01HL000001-03", limit=5)
        self.assertEqual([(a["title"], a["funder"]["code"], a["listedBy"]) for a in found["awardRecords"]], [("A demo award", "NHLBI", "nih_exporter")])
        self.assertEqual([(f["name"], f["papers"]) for f in found["papersAlsoNameItWith"]], [("As written", 4), ("National Science Foundation", 3)])
        self.assertEqual((found["papers"]["total"], found["papers"]["hasMore"]), (30, True))
        tried = parse_qs(urlsplit(self.sent[0]).query)["filter"][0]
        for spelling in "5R01HL000001-03", "R01HL000001", "R01 HL000001", "HL000001":
            self.assertIn(spelling, tried.removeprefix("funder_award_id:").split("|"))
        self.assertIn("awards.id:GF4320337338|GF4320306076|GF1", unquote(self.sent[1]))
        self.pages["https://api.openalex.org/awards?"] = {"results": []}
        self.assertIn("does not mean that there is none", self.error(action="trace_award", number="1234567", agency="NSF"))

    def test_an_agency_brings_its_units_and_a_search_says_what_it_covers(self):
        self.pages = {"https://api.openalex.org/": {"meta": {"count": 0}, "results": []}}
        found = self.result(action="search_papers", query="coral, reefs|x:y", agency="nih", year_from=2020)
        sent = parse_qs(urlsplit(self.sent[0]).query)["filter"][0].split(",")
        self.assertEqual((sent[0], sent[2]), ("title_and_abstract.search:coral reefs x y", "publication_year:2020-2100"))
        units = sent[1].removeprefix("funders.id:").split("|")
        self.assertEqual(units[0], NIH)
        self.assertIn(NHLBI, units)
        self.assertNotIn(NSF, units)
        self.assertLessEqual(len(units), 100)
        self.assertIn(f"and {len(units) - 1} units under it", found["covers"])
        self.assertIn("100 U.S. public agencies", self.result(action="search_awards", query="coral")["covers"])
        self.assertIn("No agency has the code", self.error(action="search_awards", query="coral", agency="nowhere"))

    def test_the_lists_stay_on_the_device(self):
        found = self.result(action="agencies", query="heart lung")
        self.assertIn(("NHLBI", "National Institutes of Health"), [(a["code"], a["partOf"]) for a in found["records"]])
        self.assertTrue(self.result(action="agencies", query="indiana", level="state")["total"])
        found = self.result(action="repositories", agency="HHS", query="genomics")
        self.assertTrue(all("National Institutes of Health" in r["agencies"] for r in found["records"]) and found["records"])
        self.assertIn("USAspending Award Search", [p["name"] for p in self.result(action="portals", query="spending")["records"]])
        self.assertEqual(self.sent, [])

    def test_the_guide_and_the_lists_agree(self):
        guide = (SKILLS / self.folder / "SKILL.md").read_text(encoding="utf-8")
        rows = self.module.AGENCIES
        self.assertIn(f"{len(rows):,} U.S. public agencies and units, {len(self.module.REPOSITORIES)} data repositories and "
                      f"{len(self.module.PORTALS)} official sites", guide)
        codes = [a["code"] for a in rows]
        self.assertEqual(len(codes), len({c.casefold() for c in codes}))
        self.assertLessEqual({a["parent"] for a in rows}, {*codes, ""})
        for key in "registry", "openalex":
            used = [a[key] for a in rows if a[key]]
            self.assertEqual(len(used), len(set(used)))
        self.assertTrue(all(p["url"].startswith("https://") for p in self.module.PORTALS))


ARTICLE = """<!DOCTYPE article PUBLIC "-//NLM//DTD JATS//EN" "x.dtd">
<article xmlns:m="http://www.w3.org/1998/Math/MathML"><front><article-meta><title-group><article-title>A demo paper</article-title></title-group>
<abstract><p>A short abstract.</p></abstract></article-meta></front>
<body><sec><title>Methods</title><p>We used 10<sup>2</sup> cells and CO<sub>2</sub><sup><xref ref-type="bibr" rid="b1">1</xref>,<xref ref-type="bibr" rid="b2">2</xref></sup> in all.</p>
<p>As shown [<xref ref-type="bibr" rid="b1">1</xref>] before, <inline-formula><alternatives><tex-math>\\begin{document}$$a = b$$\\end{document}</tex-math><m:math><m:mi>a</m:mi></m:math></alternatives></inline-formula> holds.</p>
<table-wrap><label>Table 1</label><caption><p>Counts.</p></caption><table><tr><th>Group</th><th>n</th></tr><tr><td>A</td><td>12</td></tr></table></table-wrap></sec>
<sec><title>Results</title><p>LONG</p><p>The end.</p></sec></body>
<back><ref-list><ref/><ref/></ref-list></back></article>"""


class Translation(Skill):
    folder, script = "translate-paper", "paper.py"
    BUCKET = "https://pmc-oa-opendata.s3.amazonaws.com/"

    def paper(self, code="CC BY", doi=DOI, **work):
        """A paper in both sites, with this license in the open dataset."""
        found = {"doi": "https://doi.org/" + DOI, "ids": {"pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/77"}, "display_name": "A demo paper",
                 "authorships": [{"author": {"display_name": "Kim Lee"}}], "abstract_inverted_index": {"short": [1], "A": [0], "abstract.": [2]}, **work}
        listed = "".join(f"<Key>PMC77.{n}/PMC77.{n}.{form}</Key>" for n in (1, 2) for form in ("json", "xml"))
        self.pages = {"https://api.openalex.org/works/": found, self.BUCKET + "?": listed.encode(),
                      self.BUCKET + "PMC77.1/PMC77.1.json": {"license_code": "TDM", "is_manuscript": True, "doi": doi, "title": "A demo paper"},
                      self.BUCKET + "PMC77.2/PMC77.2.json": {"license_code": code, "doi": doi, "title": "A demo paper"},
                      self.BUCKET + "PMC77.2/PMC77.2.xml": ARTICLE.replace("LONG", "word " * 2370).encode()}

    def test_an_open_article_comes_in_parts_with_marks_for_what_a_translation_must_keep(self):
        self.paper()
        first = self.result(action="read", id=DOI)
        self.assertEqual((first["mayTranslate"], first["license"], first["text"], first["parts"]), ("yes", "CC BY", "full text", 2))
        for piece in ("## Abstract\n\nA short abstract.", "We used 10^2 cells and CO_2[1,2] in all.", "As shown [1] before, $a = b$ holds.",
                      "Group | n\n\nA | 12"):
            self.assertIn(piece, first["content"])
        self.assertNotIn("Results", first["content"])  # A heading goes with the text under it.
        self.assertIn({"part": 2, "heading": "Results"}, first["sections"])
        self.assertTrue(self.result(action="read", id="PMC77", part=2)["content"].endswith("The end."))
        self.assertIn("has 2 parts", self.error(action="read", id="https://pubmed.ncbi.nlm.nih.gov/123/", part=3))
        self.assertIn("/works/pmid:123?", self.sent[0 - len(self.pages)] + "".join(self.sent))

    def test_text_that_may_not_be_translated_is_not_fetched(self):
        for code, answer in ("CC BY-NC-ND", "no"), ("TDM", "no"), (None, "unclear"):
            with self.subTest(code):
                self.paper(code)
                found = self.result(action="read", id=DOI)
                self.assertEqual((found["mayTranslate"], found["text"], found["content"]), (answer, "abstract", "A short abstract."))
                self.assertFalse([url for url in self.sent if url.endswith(".xml")])

    def test_a_license_from_an_index_has_to_be_confirmed(self):
        self.paper(ids={}, best_oa_location={"license": "cc-by-nc", "landing_page_url": "https://example.org/copy"})
        found = self.result(action="read", id=DOI)
        self.assertEqual((found["mayTranslate"], found["openCopy"]), ("check", "https://example.org/copy"))
        self.assertIn("Confirm it on that page", found["conditions"])

    def test_another_papers_text_is_never_used(self):
        self.paper(doi="10.1234/other")
        found = self.result(action="read", id=DOI)
        self.assertEqual((found["text"], found["mayTranslate"]), ("abstract", "unclear"))
        self.paper()
        self.pages[self.BUCKET + "PMC77.2/PMC77.2.xml"] = b'<!DOCTYPE a [<!ENTITY x "y">]><article/>'
        self.assertIn("does not read", self.error(action="read", id=DOI))

    SOURCE = "In 1,234 patients (mean age 45.6 years), drug A lowered LDL by 12.5 mg/dL [1,2] (95% CI −15.2 to −9.8; P < .001)."

    def check(self, source, draft, **more):
        found = self.result(action="check", source=source, draft=draft, **more)
        self.assertEqual(self.sent, [])
        return found, [(i["code"], i["severity"]) for i in found["issues"]]

    def test_other_ways_to_write_a_number_are_not_mistakes(self):
        for draft in ("En 1.234 pacientes (edad media 45,6 años), el fármaco A redujo el LDL en 12,5 mg/dL [1,2] (IC del 95 %: −15,2 a −9,8; P < 0,001).",
                      "У 1 234 пациентов (средний возраст 45,6 года) препарат А снизил ЛПНП на 12,5 mg/dL [1, 2] (95% ДИ от −15,2 до −9,8; P < 0,001).",
                      "لدى ١٬٢٣٤ مريضًا (متوسط العمر ٤٥٫٦ سنة)، خفّض الدواء أ مستوى LDL بمقدار ١٢٫٥ mg/dL [1,2] (فاصل الثقة ٩٥٪ من −١٥٫٢ إلى −٩٫٨؛ P < ٠٫٠٠١).",
                      "১,২৩৪ জন রোগীর (গড় বয়স ৪৫.৬ বছর) মধ্যে ওষুধ A LDL কমায় ১২.৫ mg/dL [1,2] (৯৫% CI −১৫.২ থেকে −৯.৮; P < ০.০০১)।"):
            with self.subTest(draft[:12]):
                found, issues = self.check(self.SOURCE, draft)
                self.assertEqual((found["passed"], issues), (True, []))
                self.assertEqual(found["compared"]["numbers"], 7)
        self.assertEqual(self.check("Growth was 3–5 mm at 37 °C, 10² cells, 2019–2021 [4–6].", "在37 °C下生长3-5 mm，10²个细胞，2019-2021年[4,5,6]。")[1], [])
        self.assertEqual(self.check("A change of −5 mg in NCT01234567 (https://doi.org/10.1/a) for IL-6.",
                                    "在NCT01234567中变化为−5 mg（见https://doi.org/10.1/a），涉及IL-6。")[1], [])

    def test_changed_values_signs_and_links_are_errors(self):
        for before, after, issue in (("12.5", "1.25", "number"), ("−15.2", "15.2", "number"), ("P <", "P >", "comparison"), ("[1,2]", "[1]", "citation")):
            with self.subTest(after):
                found, issues = self.check(self.SOURCE, self.SOURCE.replace(before, after))
                self.assertFalse(found["passed"])
                self.assertIn((issue, "error"), issues)
        for source, draft in ("BRCA1 in NCT01234567", "BRCA1 en NCT01234568"), ("See https://doi.org/10.1/a.", "Vea https://doi.org/10.1/b."), ("$a = b$", "$a = c$"):
            self.assertFalse(self.check(source, draft)[0]["passed"])

    def test_things_a_language_may_change_are_only_for_a_look(self):
        found, issues = self.check("Three mice got 5 mg.\n\nThe drug worked.", "3 мыши получили 5 мг.", glossary={"drug": "препарат", "rat": "крыса"})
        self.assertTrue(found["passed"])
        self.assertEqual(sorted(issues), [(code, "check") for code in ("glossary", "number", "paragraphs", "unit")])
        self.assertEqual(found["compared"]["glossaryTerms"], 1)


class CommandLine(TestCase):
    def test_both_scripts_explain_unusable_input(self):
        for name in "trace-us-funding/scripts/funding.py", "translate-paper/scripts/paper.py":
            for given, message in {"not json": "not JSON", "[]": "1 to 10", '{"action": "nothing"}': "one of these actions", '["x"]': "JSON object",
                                   " " * 300000: "256 KB"}.items():
                with self.subTest(name + given[:20]):
                    done = subprocess.run([sys.executable, "-I", "-B", str(SKILLS / name)], input=given, capture_output=True, text=True, timeout=30)
                    self.assertEqual((done.returncode, done.stderr), (2, ""))
                    self.assertIn(message, json.loads(done.stdout)["results"][0]["error"])
        done = subprocess.run([sys.executable, "-I", "-B", str(Path(SKILLS / name))], input='{"action": "check", "source": "a 1", "draft": "b 1", "x": 1}',
                              capture_output=True, text=True, timeout=30)
        self.assertIn("This action takes source, draft, glossary (optional)", done.stdout)
