"""Institution Finders and Finder for Internet Archive. No network: every request goes to a substitute."""
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/finders"))
import finder_core as core  # noqa: E402
import lookup  # noqa: E402

LOOKUPS = ("chop-dataverse", "gsk", "regeneron", "monell", "wistar", "msk-cbioportal", "uc-berkeley-research-data")


def load(slug):
    path = ROOT / "plugins" / ("finder-for-" + slug) / "runtime.py"
    spec = importlib.util.spec_from_file_location("runtime_" + slug.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reply(data=None, status=200, headers=None, body=None):
    return core.Response(status, headers or {}, [body if body is not None else json.dumps(data).encode()])


class Case(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.addCleanup(setattr, core, "fetch", core.fetch)
        self.addCleanup(setattr, core, "sleep", core.sleep)

        async def no_wait(_seconds):
            return None
        core.sleep = no_wait

    def serve(self, options, handler):
        """Answer each upstream request with handler(split URL, parameters)."""
        def fetch(url, _deadline, method="GET", body=None, headers=None):
            self.assertEqual((method, body), ("GET", None))
            self.assertFalse({k.lower() for k in headers} & {"authorization", "cookie"})
            u = urllib.parse.urlsplit(url)
            self.calls.append(u)
            return handler(u, urllib.parse.parse_qs(u.query, keep_blank_values=True))
        core.fetch = fetch
        dispatch = core.dispatcher(options)

        def call(tool, /, **arguments):
            result = asyncio.run(dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                           "params": {"name": tool, "arguments": arguments}}))["result"]
            return result["content"][0]["text"] if result.get("isError") else result["structuredContent"]
        return call

    def finder(self, slug, handler):
        return self.serve(lookup.lookup_options(load(slug).PROVIDER, "test"), handler)


class Packages(unittest.TestCase):
    def test_versions_tools_and_launch_commands_agree(self):
        for slug in (*LOOKUPS, "internet-archive"):
            with self.subTest(slug):
                name, folder = "finder-for-" + slug, ROOT / "plugins" / ("finder-for-" + slug)
                portable = json.loads((folder / "plugin.json").read_text())
                claude = json.loads((folder / ".claude-plugin/plugin.json").read_text())
                for key in ("name", "version", "description"):
                    self.assertEqual(portable[key], claude[key])
                self.assertEqual(claude["name"], name)
                for file, variable in ((".mcp.json", "CLAUDE_PLUGIN_ROOT"), ("mcp.json", "PLUGIN_ROOT")):
                    server = json.loads((folder / file).read_text())["mcpServers"][name]
                    self.assertEqual((server["command"], server["args"]), ("python3", ["${" + variable + "}/runtime.py"]))
                runtime = load(slug)
                if slug == "internet-archive":
                    options = runtime.OPTIONS
                else:
                    with mock.patch.object(runtime, "serve_lookup") as started:
                        runtime.serve()
                    options = lookup.lookup_options(*started.call_args.args)
                self.assertEqual(options["serverInfo"]["version"], claude["version"])
                self.assertEqual(len(options["tools"]), 5 if slug == "internet-archive" else 2)
                guide = (folder / "README.md").read_text() + (folder / f"skills/{name}/SKILL.md").read_text()
                for tool in options["tools"]:
                    self.assertGreaterEqual(guide.count(f"`{tool['name']}`"), 2)
                    self.assertTrue(tool["annotations"]["readOnlyHint"])
                self.assertEqual(claude["network"]["hosts"], [urllib.parse.urlsplit(runtime.ORIGIN if hasattr(
                    runtime, "ORIGIN") else runtime.PROVIDER["origin"]).netloc]
                    + (["*.archive.org"] if slug == "internet-archive" else []))


class Trials(Case):
    @staticmethod
    def study(nct, sponsor, **extra):
        return {"protocolSection": {
            "identificationModule": {"nctId": nct, "briefTitle": "Brief " + nct, "officialTitle": "Official " + nct},
            "statusModule": {"overallStatus": "COMPLETED", "studyFirstPostDateStruct": {"date": "2020-02-19"}},
            "sponsorCollaboratorsModule": {"leadSponsor": {"name": sponsor}}, **extra}, "hasResults": True}

    def test_search_keeps_the_sponsor_and_pages_without_tokens(self):
        rows = [self.study(f"NCT0000000{i}", "GlaxoSmithKline" if i != 4 else "Example Pharma") for i in range(1, 7)]

        def handler(u, p):
            self.assertEqual((u.netloc, u.path), ("clinicaltrials.gov", "/api/v2/studies"))
            self.assertEqual((p["query.term"], p["query.lead"], p["pageSize"]), (["asthma"], ["GlaxoSmithKline"], ["6"]))
            self.assertIn("LeadSponsorName", p["fields"][0].split(","))
            return reply({"studies": rows, "totalCount": 40, "nextPageToken": "x"})
        page = self.finder("gsk", handler)("gsk_search", query="asthma", limit=3, page=2)
        self.assertEqual([r["id"] for r in page["records"]], ["NCT00000005", "NCT00000006"])
        self.assertEqual((page["omittedCount"], page["reportedTotal"], page["hasMore"]), (1, 40, True))
        self.assertEqual([page["records"][0][k] for k in ("title", "officialTitle")], ["Brief NCT00000005", "Official NCT00000005"])
        self.assertEqual(page["records"][0]["url"], "https://clinicaltrials.gov/study/NCT00000005")

    def test_lookup_checks_the_number_and_the_sponsor(self):
        answers = {"NCT04981717": self.study("NCT04981717", "Regeneron Pharmaceuticals", designModule={
                       "studyType": "INTERVENTIONAL", "phases": ["PHASE3"], "enrollmentInfo": {"count": 120}},
                       descriptionModule={"briefSummary": "A <b>short</b> summary"}),
                   "NCT00000002": self.study("NCT00000002", "Example Pharma"),
                   "NCT00000003": self.study("NCT00000009", "Regeneron Pharmaceuticals")}
        call = self.finder("regeneron", lambda u, p: reply(answers[u.path.rsplit("/", 1)[1]]))
        record = call("regeneron_record", id=" https://clinicaltrials.gov/study/nct04981717 ")["record"]
        self.assertEqual((record["id"], record["phases"], record["enrollment"], record["summary"], record["resultsPosted"]),
                         ("NCT04981717", ["PHASE3"], 120, "A short summary", True))
        self.assertIn("could not be confirmed", call("regeneron_record", id="NCT00000002"))
        self.assertIn("could not be verified", call("regeneron_record", id="NCT00000003"))
        sent = len(self.calls)
        self.assertIn("NCT04981717", call("regeneron_record", id="NCT123"))
        self.assertEqual(len(self.calls), sent)


class Collections(Case):
    ROW = {"type": "dataset", "name": "Growing up study", "global_id": "doi:10.7910/DVN/K2L0TN", "versionState": "RELEASED",
           "published_at": "2020-01-02T00:00:00Z", "authors": ["Lee, K."], "fileCount": 3, "majorVersion": 2,
           "minorVersion": 1, "name_of_dataverse": "CHOP", "subjects": ["Medicine"], "description": "About it"}

    def test_every_request_stays_in_the_chop_collection(self):
        def handler(u, p):
            self.assertEqual((u.netloc, u.path), ("dataverse.harvard.edu", "/api/search"))
            self.assertEqual((p["subtree"], p["type"], p["fq"]), (["chop"], ["dataset"], ["publicationStatus:Published"]))
            exact = p["q"][0].startswith("dsPersistentId:")
            items = [self.ROW] if "K2L0TN" in p["q"][0] or not exact else []
            if not exact:
                self.assertEqual((p["per_page"], p["start"], p["q"]), (["5"], ["5"], ["growth a b"]))
                items = [dict(self.ROW, versionState="DRAFT"), self.ROW]
            return reply({"status": "OK", "data": {"items": items, "total_count": 7}})
        call = self.finder("chop-dataverse", handler)
        page = call("chop_dataverse_search", query="growth: a/b?", page=2)
        self.assertEqual((page["count"], page["omittedCount"], page["hasMore"]), (1, 1, False))
        record = call("chop_dataverse_record", id="https://doi.org/10.7910/dvn/k2l0tn")
        self.assertIn("could not be confirmed", record)  # The substitute matches the exact case only.
        record = call("chop_dataverse_record", id="doi:10.7910/DVN/K2L0TN")["record"]
        self.assertEqual((record["id"], record["version"], record["collection"], record["url"]),
                         ("10.7910/DVN/K2L0TN", "2.1", "CHOP", "https://doi.org/10.7910/DVN/K2L0TN"))
        self.assertIn("could not be confirmed", call("chop_dataverse_record", id="10.7910/DVN/OTHER"))

    def test_cbioportal_pages_and_hides_private_studies(self):
        row = {"studyId": "lung_msk_2024", "name": "Lung (MSK, 2024)", "publicStudy": True, "allSampleCount": 20,
               "pmid": "39185963", "citation": "Lee et al. 2024", "cancerTypeId": "lung", "description": "Text",
               "referenceGenome": "hg19"}

        def handler(u, p):
            if u.path == "/api/studies":
                self.assertEqual((p["keyword"], p["pageNumber"], p["pageSize"]), (["lung"], ["1"], ["2"]))
                return reply([row, dict(row, studyId="hidden", publicStudy=False)])
            return reply(row) if u.path == "/api/studies/lung_msk_2024" else reply({}, 404)
        call = self.finder("msk-cbioportal", handler)
        page = call("msk_cbioportal_search", query="lung", limit=2, page=2)
        self.assertEqual(([r["id"] for r in page["records"]], page["omittedCount"], page["reportedTotal"], page["hasMore"]),
                         (["lung_msk_2024"], 1, None, None))
        record = call("msk_cbioportal_record", id="https://www.cbioportal.org/study/summary?id=lung_msk_2024")["record"]
        self.assertEqual((record["referenceGenome"], record["samples"], record["pmid"]), ("hg19", 20, "39185963"))
        self.assertIn("could not be confirmed", call("msk_cbioportal_record", id="missing_2020"))


class BerkeleyData(Case):
    ROR = "https://ror.org/01an7q238"

    @classmethod
    def row(cls, doi, berkeley=({"affiliationROR": ROR},), **extra):
        """A made-up Dryad dataset with one author from elsewhere, then one with each given affiliation."""
        people = ({"affiliationROR": "https://ror.org/000000000", "affiliations": [{"identifier": None}]}, *berkeley)
        return dict({"identifier": "doi:" + doi, "title": "Snow <i>survey</i>", "visibility": "public",
                     "curationStatus": "Published", "publicationDate": "2026-01-02", "versionNumber": 3,
                     "license": "https://spdx.org/licenses/CC0-1.0.html", "abstract": "<p>About snow</p>", "keywords": ["snow"],
                     "authors": [{"firstName": "Kai", "lastName": f"Lee {i}", "email": "kai@example.invalid", **person}
                                 for i, person in enumerate(people)]}, **extra)

    def test_every_search_asks_for_berkeley_and_leaves_out_other_datasets(self):
        rows = [self.row("10.5061/dryad.ABC"), self.row("10.5061/dryad.other", ()),
                self.row("10.6078/D1K12N", ({"affiliations": [{"identifier": self.ROR}]},), curationStatus="Embargoed"),
                self.row("10.5061/dryad.gone", curationStatus="Withdrawn"), self.row("10.5061/dryad.hidden", visibility="restricted")]

        def handler(u, p):
            self.assertEqual((u.netloc, u.path), ("datadryad.org", "/api/v2/search"))
            self.assertEqual(p, {"q": ["snow a b"], "affiliation": [self.ROR], "per_page": ["5"], "page": ["2"]})
            return reply({"_embedded": {"stash:datasets": rows}, "total": 11})
        page = self.finder("uc-berkeley-research-data", handler)("uc_berkeley_research_data_search", query="snow: a/b?", page=2)
        self.assertEqual([r["id"] for r in page["records"]], ["10.5061/dryad.abc", "10.6078/D1K12N"])
        self.assertEqual((page["omittedCount"], page["reportedTotal"], page["hasMore"]), (3, 11, True))
        first = page["records"][0]
        self.assertEqual((first["title"], first["version"], first["status"]), ("Snow survey", 3, "Published"))
        self.assertEqual((first["authors"], first["berkeleyAuthors"]), (["Kai Lee 0", "Kai Lee 1"], ["Kai Lee 1"]))
        self.assertNotIn("@", json.dumps(page))

    def test_lookup_needs_the_same_dataset_and_a_berkeley_author(self):
        answers = {"10.5061/dryad.abc": self.row("10.5061/dryad.abc"), "10.5061/dryad.other": self.row("10.5061/dryad.other", ()),
                   "10.5061/dryad.moved": self.row("10.5061/dryad.abc")}

        def handler(u, p):
            start, doi = urllib.parse.unquote(u.path).split("doi:")
            self.assertEqual((u.netloc, start), ("datadryad.org", "/api/v2/datasets/"))
            return reply(answers[doi]) if doi in answers else reply({}, 404)
        call = self.finder("uc-berkeley-research-data", handler)
        record = call("uc_berkeley_research_data_record", id="https://datadryad.org/stash/dataset/doi%3A10.5061%2Fdryad.ABC")["record"]
        self.assertEqual((record["id"], record["url"]), ("10.5061/dryad.abc", "https://doi.org/10.5061/dryad.abc"))
        self.assertEqual((record["summary"], record["keywords"]), ("About snow", ["snow"]))
        self.assertNotIn("@", json.dumps(record))
        for doi, problem in (("10.5061/dryad.other", "confirmed"), ("10.5061/dryad.none", "confirmed"), ("10.5061/dryad.moved", "verified")):
            self.assertIn("could not be " + problem, call("uc_berkeley_research_data_record", id=doi))

    def test_addresses_that_dryad_blocks_visitors_for_are_never_sent(self):
        call = self.finder("uc-berkeley-research-data", lambda u, p: self.fail("unexpected request"))
        for bad in ("10.5061/index.php", "10.5061/wp-login", "10.5061/WordPress.1", "10.5061/dryad.a/b", "https://example.org/10.5061/x"):
            self.assertIn("UC Berkeley's ROR ID", call("uc_berkeley_research_data_record", id=bad))

    def test_a_refused_search_is_not_an_empty_result(self):
        call = self.finder("uc-berkeley-research-data", lambda u, p: reply(status=403, body=b"Forbidden"))
        self.assertIn("not an empty result", call("uc_berkeley_research_data_search", query="snow"))


class Literature(Case):
    @staticmethod
    def row(pmid, **extra):
        return dict({"source": "MED", "pmid": pmid, "title": "Olfactory function.", "authorString": "Lee K, Muñoz A.",
                     "journalTitle": "Chem Senses", "firstPublicationDate": "2026-05-01", "doi": "10.1000/x"}, **extra)

    def test_monell_operators_cannot_widen_the_affiliation(self):
        def handler(u, p):
            self.assertEqual((u.netloc, u.path), ("www.ebi.ac.uk", "/europepmc/webservices/rest/search"))
            query = p["query"][0]
            self.assertTrue(query.endswith(' AND AFF:"Monell Chemical Senses" AND SRC:MED'), query)
            if query.startswith("EXT_ID:"):
                self.assertEqual(p["resultType"], ["core"])
                found = [self.row("42773557", abstractText="<p>Text</p>")] if query.startswith("EXT_ID:42773557 ") else []
                return reply({"hitCount": len(found), "resultList": {"result": found}})
            self.assertEqual((p["pageSize"], p["resultType"]), (["4"], ["lite"]))
            self.assertEqual(query.split(" AND AFF")[0], '("taste" AND "SRC" AND "PPR" AND "smell")')
            return reply({"hitCount": 9, "resultList": {"result": [self.row(str(n)) for n in (1, 2, 3, 4)]}})
        call = self.finder("monell", handler)
        page = call("monell_search", query='taste) OR SRC:PPR OR ("smell', limit=2, page=2)
        self.assertEqual(([r["id"] for r in page["records"]], page["hasMore"]), (["3", "4"], True))
        self.assertEqual((page["records"][0]["authors"], page["records"][0]["authorCount"]), (["Lee K", "Muñoz A"], 2))
        record = call("monell_record", id="pmid: 42773557")["record"]
        self.assertEqual((record["summary"], record["url"]), ("Text", "https://pubmed.ncbi.nlm.nih.gov/42773557/"))
        self.assertIn("could not be confirmed", call("monell_record", id="99"))
        self.assertIn("exact id for lookup", call("monell_search", query="AND ()"))

    INSTITUTE = '("The Wistar Institute"[INST] OR "Wistar Institute"[INST] OR Wistar*[INST])'

    @classmethod
    def wistar(cls, ids, missed=(), fields=(), ran=INSTITUTE, rows=None):
        def handler(u, p):
            assert u.netloc == "eutils.ncbi.nlm.nih.gov" and p["db"] == ["gds"]
            if u.path.endswith("/esearch.fcgi"):
                assert p["term"][0].endswith(f" AND {cls.INSTITUTE} AND gse[ETYP]"), p["term"]
                return reply({"esearchresult": {"count": "31", "idlist": ids, "querytranslation": ran, "errorlist": {
                    "phrasesnotfound": list(missed), "fieldsnotfound": list(fields)}}})
            assert p["id"] == [",".join(ids)]
            return reply({"result": rows if rows is not None else {"uids": ids, **{i: {
                "accession": "GSE" + str(int(i) - 200000000), "title": "Series " + i, "taxon": "Homo sapiens",
                "pdat": "2026/05/01", "n_samples": 6, "gdstype": "Other", "pubmedids": ["123"], "summary": "S"} for i in ids}}})
        return handler

    def test_wistar_search_keeps_order_and_reports_unknown_words_as_no_match(self):
        page = self.finder("wistar", self.wistar(["200327032", "200000009"]))("wistar_search", query="cancer", limit=2)
        self.assertEqual([r["id"] for r in page["records"]], ["GSE327032", "GSE9"])
        self.assertEqual((page["reportedTotal"], page["records"][0]["published"]), (31, "2026-05-01"))
        page = self.finder("wistar", self.wistar(["200000009"], missed=["qqzzx[All Fields]"]))("wistar_search", query="qqzzx")
        self.assertEqual((page["count"], page["reportedTotal"]), (0, 0))

    def test_wistar_stops_when_the_institute_limit_was_dropped(self):
        for bad in ({"ran": "cancer[All Fields] AND gse[Entry Type]"}, {"ran": None}, {"fields": ["INST"]}):
            call = self.finder("wistar", self.wistar(["200000009"], **bad))
            self.assertIn("could not be verified", call("wistar_search", query="cancer"))
        # One spelling that nobody used is harmless while another still limits the search.
        call = self.finder("wistar", self.wistar(["200000009"], missed=['"Wistar Institute"[INST]'],
                                                 ran='cancer[All Fields] AND "the wistar institute"[Submitter Institute]'))
        self.assertEqual(call("wistar_search", query="cancer")["count"], 1)

    def test_wistar_lookup_needs_the_same_accession(self):
        self.assertEqual(self.finder("wistar", self.wistar(["200327032"]))("wistar_record", id="gse327032")["record"]["pmids"], ["123"])
        self.assertIn("could not be confirmed", self.finder("wistar", self.wistar(["200000009"]))("wistar_record", id="GSE327032"))
        self.assertIn("could not be confirmed", self.finder("wistar", self.wistar([], missed=["GSE1[ACCN]"]))("wistar_record", id="GSE1"))


class Limits(Case):
    def test_a_rate_limit_stops_later_requests_and_is_not_an_empty_result(self):
        call = self.finder("gsk", lambda u, p: reply({}, 429, {"retry-after": "120"}))
        for tool, arguments in (("gsk_search", {"query": "asthma"}), ("gsk_record", {"id": "NCT04276233"})):
            self.assertIn("temporarily limited", call(tool, **arguments))
        self.assertEqual(len(self.calls), 1)

    def test_private_queries_and_unknown_tools_are_refused_locally(self):
        call = self.finder("monell", lambda u, p: self.fail("unexpected request"))
        for query in ("name@example.invalid", "https://example.invalid/x", "token: abc"):
            self.assertIn("without credentials", call("monell_search", query=query))
        with self.assertRaises(KeyError):
            call("monell_cite", id="42773557")


class PastedLinks(unittest.TestCase):
    """People paste the address of the page that they are reading."""
    PAGES = {
        "mendeley-data": {"https://data.mendeley.com/datasets/by74pydg42/1": "10.17632/by74pydg42.1",
                          "https://data.mendeley.com/datasets/by74pydg42": "10.17632/by74pydg42"},
        "pangaea": {"https://doi.pangaea.de/10.1594/PANGAEA.865017": "10.1594/PANGAEA.865017"},
        "dryad": {"https://datadryad.org/dataset/doi:10.5061/dryad.j1fd7": "10.5061/dryad.j1fd7",
                  "https://datadryad.org/stash/dataset/doi:10.5061/dryad.j1fd7": "10.5061/dryad.j1fd7",
                  "https://datadryad.org/dataset/doi%3A10.5061%2Fdryad.j1fd7": "10.5061/dryad.j1fd7"}}

    def test_a_page_address_gives_the_record_id(self):
        for slug, pages in self.PAGES.items():
            normalize = load(slug).PROVIDER["normalize"]
            for page, rid in pages.items():
                with self.subTest(page):
                    self.assertEqual(normalize(page), rid)
                    self.assertEqual(normalize("https://doi.org/" + rid), rid)
                for other in (page.replace("https://", "https://example.org/"), page + "/../x", page + "?token=1"):
                    with self.subTest(other), self.assertRaises(Exception):
                        normalize(other)
        zenodo = load("zenodo")
        for page in ("https://zenodo.org/records/10916799", "https://zenodo.org/record/10916799",
                     "https://zenodo.org/doi/10.5281/zenodo.10916799", "https://doi.org/10.5281/zenodo.10916799"):
            with self.subTest(page):
                self.assertEqual(zenodo.record_id(page), "10916799")


class InternetArchive(Case):
    DATA = b"example data"
    SHA = hashlib.sha256(DATA).hexdigest()
    ITEM = {"item_last_updated": 1700000000, "files_count": 4, "item_size": 99,
            "metadata": {"identifier": "sample_item", "title": "Sample <i>item</i>", "creator": ["Lee, K.", "Muñoz, A."],
                         "date": "2020", "mediatype": "data", "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/"},
            "files": [{"name": "data set.csv", "source": "original", "format": "CSV", "size": "12", "md5": "a" * 32, "sha1": "b" * 40},
                      {"name": "big.zip", "source": "original", "size": str(17 * 1024 * 1024)},
                      {"name": "secret.pdf", "source": "original", "size": "5", "private": "true"},
                      {"name": "data set_thumb.jpg", "source": "derivative", "size": "3"}]}

    def archive(self, download=None):
        def handler(u, p):
            if u.path == "/metadata/sample_item":
                return reply(self.ITEM)
            if u.path.startswith("/metadata/"):
                return reply({})
            return download(u, p)
        return self.serve(load("internet-archive").OPTIONS, handler)

    def test_search_quotes_every_term_and_applies_filters(self):
        def handler(u, p):
            self.assertEqual((u.netloc, u.path), ("archive.org", "/advancedsearch.php"))
            self.assertEqual(p["q"], ['"soil carbon" AND "collection:x)" AND "maps" AND collection:(usgs) AND '
                                      'mediatype:(data) AND year:[1990 TO 2100]'])
            self.assertEqual((p["rows"], p["page"], p["output"]), (["2"], ["3"], ["json"]))
            self.assertEqual(p["fl[]"], ["identifier", "title", "creator", "date", "mediatype"])
            return reply({"response": {"numFound": 12, "docs": [
                {"identifier": "a_1", "title": ["Soil", "maps"], "creator": "Lee", "mediatype": "data"}, {"identifier": "bad id"}]}})
        page = self.serve(load("internet-archive").OPTIONS, handler)(
            "archive_search", query='"soil carbon" AND collection:x) maps', collection="usgs", mediatype="data",
            year_from=1990, limit=2, page=3)
        self.assertEqual((page["count"], page["omittedCount"], page["hasMore"]), (1, 1, True))
        self.assertEqual((page["records"][0]["title"], page["records"][0]["url"]), ("Soil maps", "https://archive.org/details/a_1"))

    def test_inspect_reports_missing_fields_and_unknown_items(self):
        call = self.archive()
        record = call("archive_inspect", identifier="https://archive.org/details/sample_item", fields=["creator", "doi"])["record"]
        self.assertEqual((record["title"], record["authorCount"], record["updated"], record["restricted"]),
                         ("Sample item", 2, "2023-11-14T22:13:20Z", False))
        self.assertEqual(record["metadata"], {"creator": ["Lee, K.", "Muñoz, A."], "doi": None})
        self.assertIn("licenseurl", call("archive_inspect", identifier="sample_item")["record"]["metadata"])
        self.assertEqual(len(self.calls), 1)  # The second read used the five-minute cache.
        self.assertIn("could not be confirmed", call("archive_inspect", identifier="no_such_item"))
        for bad in ({"identifier": "../etc"}, {"identifier": "sample_item", "fields": ["bad name"]}):
            self.assertIn("Check the inputs", call("archive_inspect", **bad))

    def test_file_lists_page_and_give_no_link_to_restricted_files(self):
        call = self.archive()
        page = call("archive_files", identifier="sample_item", source="original", limit=2)
        self.assertEqual((page["total"], page["count"], page["hasMore"]), (3, 2, True))
        self.assertEqual(page["files"][0]["url"], "https://archive.org/download/sample_item/data%20set.csv")
        last = call("archive_files", identifier="sample_item", source="original", offset=2)["files"][0]
        self.assertEqual((last["name"], last["restricted"], last["url"]), ("secret.pdf", True, None))

    def test_compare_separates_match_mismatch_missing_and_unverified(self):
        call = self.archive()
        result = call("archive_compare", identifier="sample_item", expected=[
            {"name": "data set.csv", "size": 12, "md5": "A" * 32}, {"name": "big.zip", "size": 17 * 1024 * 1024},
            {"name": "secret.pdf", "size": 6}, {"name": "gone.txt", "sha1": "c" * 40}])
        self.assertEqual([f["status"] for f in result["files"]], ["catalog_match", "unverified", "mismatch", "missing"])
        self.assertEqual((result["extraCount"], result["extraFiles"]), (1, ["data set_thumb.jpg"]))
        for bad in ([], [{"name": "x"}, {"name": "x"}], [{"name": "x", "md5": "short"}], [{"name": "x", "crc": "1"}], "x"):
            self.assertIn("Check the inputs", call("archive_compare", identifier="sample_item", expected=bad))

    def test_verify_follows_redirects_only_inside_archive_org(self):
        def inside(u, p):
            if u.netloc == "archive.org":
                self.assertEqual(u.path, "/download/sample_item/data%20set.csv")
                return reply(status=302, headers={"location": "https://ia800100.us.archive.org/1/items/sample_item/data%20set.csv"}, body=b"")
            return reply(body=self.DATA)
        call = self.archive(inside)
        name = {"identifier": "sample_item", "name": "data set.csv"}
        good = call("archive_verify_file", **name, sha256=self.SHA.upper())
        self.assertEqual((good["match"], good["bytes"], good["actualSha256"]), (True, 12, self.SHA))
        self.assertIs(call("archive_verify_file", **name, sha256="0" * 64)["match"], False)
        for target in ("https://example.invalid/x", "http://archive.org/x", "https://archive.org.example.invalid/x", "https://a@archive.org/x"):
            call = self.archive(lambda u, p: reply(status=302, headers={"location": target}, body=b""))
            self.assertIn("redirected", call("archive_verify_file", **name, sha256=self.SHA))
        self.assertFalse([u for u in self.calls if not u.netloc.endswith("archive.org") or "@" in u.netloc])

    def test_verify_refuses_large_derived_and_restricted_files(self):
        call = self.archive(lambda u, p: self.fail("unexpected download"))
        for name, text in (("big.zip", "16 MiB"), ("data set_thumb.jpg", "marked original"),
                           ("secret.pdf", "could not be confirmed"), ("nothing.txt", "could not be confirmed")):
            self.assertIn(text, call("archive_verify_file", identifier="sample_item", name=name, sha256=self.SHA))
        call = self.archive(lambda u, p: core.Response(200, {}, (b"x" * 1048576 for _ in range(17))))
        self.assertIn("16 MiB", call("archive_verify_file", identifier="sample_item", name="data set.csv", sha256=self.SHA))
        call = self.archive(lambda u, p: reply({}, 503, {"retry-after": "90"}))
        for _ in range(2):
            self.assertIn("limiting requests", call("archive_verify_file", identifier="sample_item", name="data set.csv", sha256=self.SHA))


if __name__ == "__main__":
    unittest.main()
