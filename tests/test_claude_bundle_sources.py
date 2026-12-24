"""Check the sources that only Open Scholarship Finders reads. No network: every record here is made up."""
import re
from urllib.parse import parse_qs, urlsplit

from test_claude_bundle import CONFIG, SCRIPTS, Offline, Reply

OWN = ("arxiv", "genie", "gnomad", "open_data", "specimens", "us_research")


def query(url):
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


class Sources(Offline):
    def search(self, source, body, words="coral", **more):
        self.reply = body if callable(body) else lambda url: Reply(body)
        answer, = self.ask({"action": "search", "source": source, "query": words, **more})
        return answer.get("result") or answer

    def record(self, source, body, rid):
        self.reply = body if callable(body) else lambda url: Reply(body)
        answer, = self.ask({"action": "record", "source": source, "id": rid, "refresh": True})
        return answer["result"]["record"] if "result" in answer else answer

    def test_help_is_translated(self):
        text = self.find.finder_core.say.__globals__["TEXT"]
        helps = set()
        for name in OWN:
            module = self.find.finder(name)
            helps |= {p["idHelp"] for p in getattr(module, "PROVIDERS", {}).values() or [module.PROVIDER]}
        self.assertEqual(len(helps), 7)
        for english in helps:
            self.assertEqual(len(text[english]), 5, english)
            for words in text[english]:
                self.assertEqual(sorted(re.findall(r"\{\w+\}", words)), sorted(re.findall(r"\{\w+\}", english)))

    def test_keys_match_the_settings(self):
        for source in CONFIG["sources"]:
            if source.get("finder") in OWN:
                module = self.find.finder(source["finder"])
                provider = module.PROVIDERS[source["key"]] if hasattr(module, "PROVIDERS") else module.PROVIDER
                self.assertEqual((provider["key"], provider["name"]), (source["key"].replace("-", "_"), source["name"]))
                self.assertEqual(provider["origin"], "https://" + source["host"])

    # --- Open data portals ---
    def test_socrata_keeps_to_one_portal(self):
        def row(rid, site):
            return {"resource": {"id": rid, "name": "Tree <b>counts</b>", "type": "dataset", "attribution": "Parks", "description": "All trees.",
                                 "updatedAt": "2026-02-03T04:05:06.000Z", "data_updated_at": "2025-01-02T00:00:00.000Z"},
                    "metadata": {"domain": site, "license": "Public Domain"}, "classification": {"domain_category": "Environment"}}
        rows = {"results": [row("abcd-1234", "data.cityofnewyork.us"), row("wxyz-9876", "data.example.org")], "resultSetSize": 40}
        found = self.search("nyc-open-data", rows, "trees", limit=2, page=3)
        self.assertEqual(query(self.sent[0]), {"domains": "data.cityofnewyork.us", "search_context": "data.cityofnewyork.us",
                                               "q": "trees", "limit": "2", "offset": "4"})
        self.assertEqual([(r["id"], r["title"], r["url"]) for r in found["records"]],
                         [("abcd-1234", "Tree counts", "https://data.cityofnewyork.us/d/abcd-1234")])
        self.assertEqual((found["omittedCount"], found["reportedTotal"], found["hasMore"]), (1, 40, True))
        for given in ("ABCD-1234", "https://data.cityofnewyork.us/d/abcd-1234",
                      "https://data.cityofnewyork.us/Environment/Tree-counts/abcd-1234/about_data"):
            record = self.record("nyc-open-data", {"results": rows["results"][:1]}, given)
            self.assertEqual(query(self.sent[0]), {"domains": "data.cityofnewyork.us", "ids": "abcd-1234"})
            self.assertEqual((record["dataUpdated"], record["updated"], record["publisher"], record["summary"]),
                             ("2025-01-02", "2026-02-03", "Parks", "All trees."))
        self.assertIn("could not be confirmed", self.record("nyc-open-data", {"results": rows["results"][1:]}, "wxyz-9876")["error"])
        self.assertIn("data.ny.gov", self.record("open-new-york", {}, "https://data.cityofnewyork.us/d/abcd-1234")["error"])
        self.assertEqual(self.sent, [])

    def test_analyze_boston(self):
        rid = "00000000-1111-2222-3333-444444444444"
        row = {"id": rid, "name": "bike-counts", "title": "Bike counts", "state": "active", "private": False, "notes": "Counts by hour.",
               "license_title": "PDDL", "metadata_modified": "2026-05-06T07:08:09.1", "organization": {"title": "Streets"},
               "resources": [{"format": "csv"}, {"format": "CSV"}, {"format": "PDF"}, {}]}
        found = self.search("analyze-boston", {"success": True, "result": {"count": 1, "results": [row, dict(row, private=True)]}},
                            'title:bike* "bike counts"')
        self.assertEqual(query(self.sent[0])["q"], 'title bike "bike counts"')  # Search syntax is plain text here.
        self.assertEqual(found["records"], [{
            "id": rid, "title": "Bike counts", "url": "https://data.boston.gov/dataset/bike-counts", "source": "Analyze Boston catalog",
            "name": "bike-counts", "publisher": "Streets", "formats": ["CSV", "PDF"], "updated": "2026-05-06", "license": "PDDL"}])
        for given in rid, "bike-counts", "https://data.boston.gov/dataset/bike-counts/":
            self.assertEqual(self.record("analyze-boston", {"success": True, "result": row}, given)["summary"], "Counts by hour.")
        self.assertIn("error", self.record("analyze-boston", {"success": True, "result": row}, "other-counts"))
        self.assertIn("error", self.record("analyze-boston", {"success": False}, rid))

    def test_open_data_philly_is_searched_on_the_device(self):
        def row(slug, title, text="", **more):
            return {"identifier": slug, "title": title, "description": text, "accessLevel": "public", "keyword": ["Parks"],
                    "publisher": {"name": "City"}, "distribution": [{"format": "SHP"}], "license": "https://example.org/terms", **more}
        catalog = {"dataset": [row("repairs", "Repair shops"), row("bikes", "Bicycle racks", "Near each park"), row("Trails", "Park trails"),
                               row("hidden", "Park plans", accessLevel="non-public"), row("lots", "Parking lots"), "not a row"]}
        self.reply = lambda url: Reply(catalog)
        parks, second, air, one = self.ask(
            {"action": "search", "source": "open-data-philly", "query": "park", "limit": 2},
            {"action": "search", "source": "open-data-philly", "query": "park", "limit": 2, "page": 2},
            {"action": "search", "source": "open-data-philly", "query": "air"},
            {"action": "record", "source": "open-data-philly", "id": "https://opendataphilly.org/datasets/Trails/"})
        self.assertEqual(self.sent, ["https://opendataphilly.org/data.json"])  # Read once for the whole run.
        self.assertEqual([r["title"] for r in parks["result"]["records"]], ["Park trails"])  # The plan is not public.
        self.assertEqual((parks["result"]["omittedCount"], parks["result"]["reportedTotal"]), (1, 5))
        self.assertEqual([r["title"] for r in second["result"]["records"]], ["Parking lots", "Repair shops"])
        self.assertEqual(air["result"]["records"], [])  # Not in "Repair".
        self.assertEqual(one["result"]["record"]["url"], "https://opendataphilly.org/datasets/Trails/")
        self.assertIn("error", self.record("open-data-philly", catalog, "none"))

    def test_massgis(self):
        rid = "0123456789abcdef0123456789abcdef"
        row = {"id": rid, "properties": {"title": "Wetlands", "type": "Feature Service", "access": "public", "source": "MassDEP",
                                         "created": 1398266829000, "modified": 1703788182000, "license": "custom",
                                         "licenseInfo": "<p>Credit <b>MassDEP</b>.</p>", "description": "<div>All wetlands.</div>"}}
        private = {"id": rid, "properties": dict(row["properties"], access="org")}
        found = self.search("massgis", {"features": [row, private], "numberMatched": 12}, "wetlands", limit=5, page=2)
        self.assertEqual(query(self.sent[0]), {"q": "wetlands", "limit": "5", "startindex": "6"})
        self.assertEqual((found["count"], found["omittedCount"], found["hasMore"]), (1, 1, True))
        record = self.record("massgis", row, f"https://gis.data.mass.gov/datasets/{rid}/explore")
        self.assertTrue(self.sent[0].endswith("/items/" + rid))
        self.assertEqual((record["created"], record["updated"], record["license"], record["summary"]),
                         ("2014-04-23", "2023-12-28", "Credit MassDEP.", "All wetlands."))
        self.assertIn("error", self.record("massgis", private, rid))

    def test_dvrpc_words_cannot_change_the_filter(self):
        def row(number):
            return {"attributes": {"recordnum": number, "setdate": 1794355200000, "road": "wbroad st", "rdprefix": "CR", "route": 518,
                                   "mun_name": "Hopewell Borough", "co_name": "Mercer ", "volume": 6927, "type": "Class", "cntdir": "both"}}
        found = self.search("dvrpc", {"features": [row(187163.0)]}, "Broad Street, O'Brien') OR (1=1 -- US 1")
        where = query(self.sent[0])["where"]
        self.assertEqual(re.findall(r"LIKE '%(\w+)%' OR UPPER\(mun", where), ["BROAD", "BRIEN", "OR", "US"])
        self.assertEqual(where.count("route=1 OR"), 3)
        self.assertNotRegex(where, r"--|;|''|1=1")
        self.assertEqual((found["records"][0]["title"], found["records"][0]["county"], found["reportedTotal"], found["hasMore"]),
                         ("Traffic count: wbroad st, Hopewell Borough, Mercer", "Mercer", 1, False))
        more = self.search("dvrpc", {"features": [row(1), row(2)], "exceededTransferLimit": True}, "broad", limit=2)
        self.assertEqual((more["reportedTotal"], more["hasMore"]), (None, None))
        past = self.search("dvrpc", {"features": []}, "broad", limit=2, page=4)
        self.assertEqual((past["count"], past["reportedTotal"]), (0, None))
        self.assertIn("error", self.search("dvrpc", {"features": []}, "the street"))
        self.assertEqual(self.sent, [])
        record = self.record("dvrpc", {"features": [row(187163.0)]}, "187163")
        self.assertEqual((record["id"], record["route"], record["counted"], record["reportedVolume"], record["direction"]),
                         ("187163", "CR 518", "2026-11-11", 6927, "both"))
        self.assertEqual(query(record["url"]), {"where": "recordnum=187163", "outFields": "*", "f": "html"})
        self.assertIn("error", self.record("dvrpc", {"error": {"code": 400}}, "187163"))

    # --- Specimens, genes and articles ---
    def test_a_specimen_of_another_collection_is_not_counted(self):
        def row(number, dataset="4bfac3ea-8763-4f4b-a71a-76a6f5f243d3"):
            return {"key": number, "datasetKey": dataset, "scientificName": "Rana example Author, 1900", "catalogNumber": "A-1",
                    "country": "France", "recordedBy": "A. Collector", "license": "http://creativecommons.org/licenses/by-nc/4.0/legalcode"}
        found = self.search("harvard-mcz", {"results": [row(1), row(2, "another")], "count": 31}, "Rana", limit=10, page=2)
        self.assertEqual(query(self.sent[0]), {"datasetKey": row(1)["datasetKey"], "q": "Rana", "limit": "10", "offset": "10"})
        self.assertEqual([(r["id"], r["title"]) for r in found["records"]], [("1", "Rana example Author, 1900, A-1")])
        self.assertNotIn("recordedBy", found["records"][0])
        record = self.record("harvard-mcz", row(476568070), "https://www.gbif.org/occurrence/476568070")
        self.assertEqual((record["recordedBy"], record["url"]), ("A. Collector", "https://www.gbif.org/occurrence/476568070"))
        self.assertIn("error", self.record("harvard-mcz", row(5, "another"), "5"))
        self.assertIn("error", self.record("harvard-mcz", row(6), "5"))

    def test_gnomad_genes(self):
        rows = [{"ensembl_id": f"ENSG0000000000{n}", "symbol": f"ABC{n}"} for n in range(1, 4)]
        found = self.search("gnomad", {"data": {"gene_search": rows}}, "ABC", limit=2, page=2)
        self.assertEqual([(r["id"], r["title"]) for r in found["records"]], [("ENSG00000000003", "ABC3")])
        self.assertEqual((found["reportedTotal"], found["hasMore"]), (3, False))
        gene = {"gene_id": "ENSG00000000001", "symbol": "ABC1", "name": "example gene", "chrom": "17", "start": 5, "stop": 9, "strand": "-"}
        for given, sent in (("abc1", '{"symbol":"abc1"}'), ("ensg00000000001", '{"id":"ENSG00000000001"}'),
                            ("https://gnomad.broadinstitute.org/gene/ENSG00000000001?dataset=gnomad_r4", '{"id":"ENSG00000000001"}')):
            record = self.record("gnomad", {"data": {"gene": gene}}, given)
            self.assertEqual(query(self.sent[0])["variables"], sent)
            self.assertEqual((record["id"], record["name"], record["start"], record["referenceGenome"]),
                             ("ENSG00000000001", "example gene", 5, "GRCh38"))
        self.assertIn("error", self.record("gnomad", {"data": {"gene": gene}}, "XYZ9"))
        for said, answer in (("Gene not found", "could not be confirmed"), ("Query rate limit exceeded.", "temporarily limited"),
                             ("An unknown error occurred", "could not be verified")):
            self.assertIn(answer, self.record("gnomad", {"errors": [{"message": said}], "data": None}, "ABC1")["error"])

    def test_genie_articles_do_not_change_monell(self):
        row = {"source": "MED", "pmid": "12345678", "title": "An example article.", "authorString": "One A, Two B.", "abstractText": "Text."}
        body = {"resultList": {"result": [row]}, "hitCount": 1}
        self.assertEqual(self.search("genie", body, "lung AND cancer")["records"][0]["id"], "12345678")
        self.assertEqual(query(self.sent[0])["query"], '("lung" AND "cancer") AND "Project GENIE" AND SRC:MED')
        self.assertEqual(self.record("genie", body, "pmid: 12345678")["summary"], "Text.")
        self.search("monell", body, "taste")
        self.assertIn("Monell", query(self.sent[0])["query"])

    def test_us_research_needs_a_us_author_and_an_open_copy(self):
        def row(number, country="US", kind="repository", is_open=True):
            return {"id": f"https://openalex.org/W{number}", "display_name": "Example work", "doi": "https://doi.org/10.1234/x", "type": "article",
                    "authorships": [{"author": {"display_name": "A. Author"}, "institutions": [
                        {"display_name": "Example University", "country_code": country}]}],
                    "locations": [{"is_oa": False, "source": {"type": "repository", "display_name": "PubMed"}},
                                  {"is_oa": is_open, "source": {"type": kind, "display_name": "Example Archive"}}, {"source": None}]}
        rows = [row(1), row(2, country="CA"), row(3, kind="journal"), row(4, is_open=False)]
        found = self.search("us-research", {"results": rows, "meta": {"count": 9}}, "coral reefs", limit=4)
        self.assertEqual(query(self.sent[0])["filter"],
                         "authorships.institutions.country_code:US,open_access.any_repository_has_fulltext:true")
        self.assertEqual([(r["id"], r["usInstitutions"], r["repositories"]) for r in found["records"]],
                         [("W1", ["Example University"], ["Example Archive"])])
        self.assertEqual((found["omittedCount"], found["hasMore"]), (3, True))
        record = self.record("us-research", row(7), "https://doi.org/10.1234/x")  # Its OpenAlex ID is looked up first.
        self.assertEqual([urlsplit(url).path for url in self.sent], ["/works/doi:10.1234/x", "/works/W7"])
        self.assertEqual(record["url"], "https://doi.org/10.1234/x")

    def test_no_module_forwards_a_link_or_address_from_a_source(self):
        text = "".join((SCRIPTS / "finders" / (name + ".py")).read_text(encoding="utf-8") for name in OWN)
        for field in ("contactPoint", "hasEmail", "downloadURL", "accessURL", "landing_page_url", "contact_email", "maintainer_email"):
            self.assertNotIn(field, text)
