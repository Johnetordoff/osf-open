#!/usr/bin/env python3
"""Offline tests for the R1 recovery Finders. Synthetic records only; no network."""
import asyncio
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finders  # noqa: E402
import live_check  # noqa: E402
from finders import core  # noqa: E402

UUID = "abcdef11-2222-3333-4444-555555555555"
OTHER = "99999999-2222-3333-4444-555555555555"
COMMUNITY = "aaaaaaaa-2222-3333-4444-555555555555"
ROR = "https://ror.org/01an7q238"
folder = tempfile.TemporaryDirectory()
finders.TURNS = os.path.join(folder.name, "turns.sqlite")

SITES = {
    "dspace": {"kind": "dspace", "api": "https://ir.example.edu/server/api", "site": "https://ir.example.edu"},
    "scoped": {"kind": "dspace", "api": "https://api.example.edu/server/api", "site": "https://ir.example.edu",
               "community": COMMUNITY},
    "dataverse": {"kind": "dataverse", "origin": "https://data.example.edu"},
    "collection": {"kind": "dataverse", "origin": "https://data.example.edu", "collection": "campus"},
    "dryad": {"kind": "dryad", "ror": ROR},
    "figshare": {"kind": "figshare", "institution": 7, "site": "https://hub.example.edu", "doi": "10.1184/R1/"},
    "escholarship": {"kind": "escholarship", "unit": "ucx"},
    "datacommons": {"kind": "datacommons", "base": "https://dc.example.edu/discovery"},
    "invenio": {"kind": "invenio", "origin": "https://rdm.example.edu"},
}


def item(rid=UUID, owners=(), **changes):
    owner = None
    for name in reversed(owners):
        owner = {"uuid": name, "_embedded": {"parentCommunity": owner}}
    return dict({"_embedded": {"owningCollection": owner}, "uuid": rid, "handle": "1234/5", "name": "Tidal marsh survey", "type": "item", "inArchive": True,
                 "discoverable": True, "withdrawn": False, "metadata": {
                     "dc.title": [{"value": "Tidal marsh survey"}], "dc.contributor.author": [{"value": "Rivera, A."}],
                     "dc.date.issued": [{"value": "2020"}],
                     "dc.identifier.uri": [{"value": "https://doi.org/10.1234/abc"}]}}, **changes)


def dspace(*items, total=None):
    found = {"page": {"totalElements": len(items) if total is None else total}}
    if items:
        found["_embedded"] = {"objects": [{"_embedded": {"indexableObject": x}} for x in items]}
    return {"_embedded": {"searchResult": found}}


def hit(doi="10.1234/ABC", **changes):
    return dict({"type": "dataset", "name": "Tidal marsh survey", "global_id": "doi:" + doi,
                 "published_at": "2020-01-02T00:00:00Z", "authors": ["Rivera, A."]}, **changes)


def hits(*rows, total=None):
    return {"status": "OK", "data": {"items": list(rows), "total_count": len(rows) if total is None else total}}


def version(doi="10.1234/ABC", state="RELEASED", owners=("root",), title="Tidal marsh survey"):
    owner = None
    for name in reversed(owners):
        owner = dict({"type": "DATAVERSE", "identifier": name}, **({"isPartOf": owner} if owner else {}))
    return {"status": "OK", "data": {
        "isPartOf": owner, "versionState": state, "datasetPersistentId": "doi:" + doi, "versionNumber": 1, "versionMinorNumber": 0,
        "publicationDate": "2020-01-02", "metadataBlocks": {"citation": {"fields": [
            {"typeName": "title", "value": title},
            {"typeName": "author", "value": [{"authorName": {"value": "Rivera, A."}}]}]}}}}


def dataset(ror=ROR, **changes):
    return dict({"identifier": "doi:10.5061/dryad.abc", "title": "Tidal marsh survey", "visibility": "public",
                 "curationStatus": "Published", "publicationDate": "2020-01-02", "authors": [
                     {"firstName": "Ana", "lastName": "Rivera", "email": "ana@example.edu",
                      "affiliationROR": "https://ror.org/other", "affiliations": [{"identifier": ror}]}]}, **changes)


def article(rid=7654321, site="https://hub.example.edu", **changes):
    return dict({"id": rid, "title": "Tidal marsh survey", "doi": "10.1184/R1/%d.v2" % rid, "version": 2,
                 "url_public_html": site + "/articles/dataset/Tidal/%d" % rid, "published_date": "2020-01-02",
                 "authors": [{"full_name": "Ana Rivera"}]}, **changes)


def paper(rid="ab12cd34", **changes):
    return dict({"id": "ark:/13030/qt" + rid, "status": "PUBLISHED", "title": "Tidal marsh survey",
                 "published": "2020-01-02", "authors": {"total": 1, "nodes": [{"name": "Rivera, A."}]},
                 "units": [{"id": "ucx_series", "parents": [{"id": "ucx_dept", "parents": [{"id": "ucx"}]}]}]}, **changes)


def work(state="approved"):
    return {"id": "doi-10-34770-ab12-cd34", "state_ssi": state, "title_tesim": ["Tidal marsh survey"],
            "uri_ssim": ["https://doi.org/10.34770/ab12-cd34"], "author_tesim": ["Rivera, A."]}


def deposit(rid="ab1cd-2ef34", **changes):
    return dict({"id": rid, "is_published": True, "access": {"record": "public"}, "pids": {"doi": {"identifier": "10.1234/x"}},
                 "metadata": {"title": "Tidal marsh survey", "publication_date": "2020", "description": "<p>Notes</p>",
                              "resource_type": {"title": {"en": "Dataset"}},
                              "creators": [{"person_or_org": {"name": "Rivera, Ana"}}]}}, **changes)


class Source:
    """One campus with scripted replies: each reply is JSON data, or (status, headers, text)."""

    def __init__(self, site, *replies):
        self.options = finders.options(dict(SITES[site], key="000", id="campus", school="Example University",
                                            repository="Example Repository", interval=0))
        self.replies, self.requests = list(replies), []

    def fetch(self, url, deadline, method="GET", body=None, headers=None):
        self.requests.append((method, url, json.loads(body) if body else None))
        reply = self.replies.pop(0)
        status, headers, text = reply if isinstance(reply, tuple) else (200, {}, json.dumps(reply))
        return core.Response(status, headers, [text.encode()])

    def call(self, tool, **args):
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "campus_" + tool, "arguments": args}}
        with mock.patch.object(core, "fetch", finders.watched(self.fetch, self.options["client"])):
            answer = asyncio.run(core.dispatcher(self.options)(message))["result"]
        return answer.get("structuredContent") or answer["content"][0]["text"]

    def search(self, query="tidal marsh", **args):
        return self.call("search", query=query, **args)

    def record(self, rid):
        return self.call("record", id=rid)

    def params(self, index=-1):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.requests[index][1]).query))


class Adapters(unittest.TestCase):
    maxDiff = None

    def confirmed(self, source, rid, title="Tidal marsh survey"):
        found = source.record(rid)
        self.assertIsInstance(found, dict, found)
        self.assertEqual(found["record"]["title"], title)
        return found["record"]

    def refused(self, source, rid, message="could not be confirmed"):
        self.assertIn(message, source.record(rid))

    def test_dspace(self):
        s = Source("dspace", dspace(item(), item(OTHER, withdrawn=True), total=12), item(), dspace(item()))
        page = s.search("Tidal: (marsh) OR *", limit=2, page=4)
        self.assertEqual(s.params(), {"query": "tidal marsh or", "dsoType": "item", "page": "3", "size": "2"})
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"], page["hasMore"]], [1, 1, 12, True])
        record = self.confirmed(s, "https://ir.example.edu/items/" + UUID.upper())
        self.assertEqual(s.requests[-1][1], "https://ir.example.edu/server/api/core/items/" + UUID)
        self.assertEqual([record["url"], record["doi"], record["authors"], record["authorCount"]],
                         ["https://ir.example.edu/items/" + UUID, "10.1234/abc", ["Rivera, A."], 1])
        self.confirmed(s, "https://hdl.handle.net/1234/5")
        self.assertEqual(s.params(), {"query": 'handle:"1234/5"', "dsoType": "item", "page": "0", "size": "2",
                                      "configuration": "default-relationships"})
        self.assertEqual(len(s.requests), 3)

    def test_dspace_refuses_hidden_and_different_items(self):
        for changes in ({"withdrawn": True}, {"discoverable": False}, {"inArchive": False}, {"handle": None},
                        {"withdrawn": None}, {"discoverable": None}, {"inArchive": None}):
            self.refused(Source("dspace", item(**changes)), UUID)
        self.refused(Source("dspace", item(OTHER)), UUID, "could not be verified")
        self.refused(Source("dspace", dspace()), "9999/5")
        self.refused(Source("dspace", dspace(item())), "9999/5", "could not be verified")
        self.assertIn("could not be verified", Source("dspace", {}).search())  # Not an empty result.
        self.assertIn("handle", Source("dspace").record("10.1234/abc"))  # A DOI is not a handle.
        empty = Source("dspace", dspace()).search()
        self.assertEqual([empty["count"], empty["reportedTotal"], empty["hasMore"]], [0, 0, False])

    def test_dspace_leaves_out_another_campus_by_its_handles(self):
        with mock.patch.dict(SITES["dspace"], handles="1234/"):
            s = Source("dspace", dspace(item(), item(OTHER, handle="1235/6")), item(OTHER, handle="1235/6"), item())
            page = s.search()
            self.assertEqual([page["count"], page["omittedCount"]], [1, 1])
            self.assertEqual(s.params()["query"], "tidal marsh AND handle:1234*")
            self.refused(s, OTHER)
            self.confirmed(s, UUID)

    def test_shared_dspace_stays_in_the_community(self):
        # DSpace ignores an unknown scope, so the community is also a required part of every query.
        inside = ' AND location.comm:"' + COMMUNITY + '"'
        mine = item(owners=("collection", "department", COMMUNITY, "root"))
        s = Source("scoped", dspace(item()), mine, dspace(item()), mine)
        page = s.search("Tidal OR marsh")
        self.assertEqual([page["count"], s.params()["scope"], s.params()["query"]], [1, COMMUNITY, "tidal or marsh" + inside])
        self.assertIn("only shares here", page["warnings"][0])
        self.confirmed(s, UUID)
        self.assertEqual(s.requests[-1][1], "https://api.example.edu/server/api/core/items/" + UUID
                         + "?embed=owningCollection/parentCommunity/parentCommunity/parentCommunity/parentCommunity"
                           "/parentCommunity/parentCommunity")
        self.confirmed(s, "1234/5")
        self.assertEqual(s.params(-2)["query"], 'handle:"1234/5"' + inside)
        # A search also finds items that another member owns and only shares here. The owners decide.
        for owners in (("collection", "other campus"), ()):
            self.refused(Source("scoped", item(owners=owners)), UUID)
            self.refused(Source("scoped", dspace(item()), item(owners=owners)), "1234/5")
        self.refused(Source("scoped", dspace()), "1234/5")

    def test_dataverse(self):
        s = Source("dataverse", hits(hit(), hit(global_id="hdl:1234/5"), hit(versionState="DRAFT"), hit(published_at=None),
                                      hit(type="file"), total=30), version())
        page = s.search(limit=5, page=3)
        self.assertEqual([page["count"], page["omittedCount"]], [1, 4])
        self.assertEqual(s.params(), {"q": "tidal marsh", "type": "dataset", "fq": "isHarvested:false", "per_page": "5",
                                      "start": "10", "show_relevance": "false", "show_facets": "false"})
        record = self.confirmed(s, "https://doi.org/10.1234/ABC")
        self.assertIn("/versions/:latest-published?persistentId=doi%3A10.1234%2FABC", s.requests[-1][1])
        self.assertEqual([record["version"], record["authors"]], ["1.0", ["Rivera, A."]])
        self.assertEqual(finders.Dataverse(SITES["dataverse"]).normalize(record["url"]), "10.1234/ABC")
        self.refused(Source("dataverse", version(state="DEACCESSIONED")), "10.1234/ABC")
        self.refused(Source("dataverse", version("10.1234/XYZ")), "10.1234/ABC", "could not be verified")

    def test_dataverse_collection_proves_membership(self):
        s = Source("collection", hits(hit()), version(owners=("department", "Campus", "root")))
        page = s.search()
        self.assertEqual([page["count"], s.params()["subtree"]], [1, "campus"])
        self.assertIn("only links to", page["warnings"][0])
        self.confirmed(s, "doi:10.1234/ABC")
        self.assertEqual([s.params()["returnOwners"], s.params()["excludeFiles"]], ["true", "true"])
        for owners in (("other", "root"), ()):
            self.refused(Source("collection", version(owners=owners)), "10.1234/ABC")
        self.assertIn("HTTP 400", Source("collection", (400, {}, "{}")).search())  # Unknown collection.

    def test_dryad(self):
        s = Source("dryad", {"total": 40, "_embedded": {"stash:datasets": [dataset(), dataset("https://ror.org/x")]}},
                   dataset())
        page = s.search(limit=2, page=3)
        self.assertEqual(s.params(), {"q": "tidal marsh", "affiliation": ROR, "per_page": "2", "page": "3"})
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"]], [1, 1, 40])
        record = self.confirmed(s, "https://datadryad.org/dataset/doi:10.5061/dryad.abc")
        self.assertTrue(s.requests[-1][1].endswith("/api/v2/datasets/doi%3A10.5061%2Fdryad.abc"))
        self.assertEqual([record["authors"], record["status"]], [["Ana Rivera"], "Published"])
        self.assertNotIn("@", json.dumps(record))
        for status in ("Embargoed", "Curation"):  # Public, and the status says why to look twice.
            found = self.confirmed(Source("dryad", dataset(curationStatus=status)), "10.5061/dryad.abc")
            self.assertEqual(found["status"], status)
        for bad in (dataset("https://ror.org/x"), dataset(visibility="restricted"), dataset(visibility=None),
                    dataset(curationStatus="Withdrawn"), dataset(curationStatus="Retracted"),
                    {"identifier": "doi:10.5061/dryad.abc", "message": "Identifier cannot be viewed."}):
            self.refused(Source("dryad", bad), "10.5061/dryad.abc")
        self.refused(Source("dryad", dataset(identifier="doi:10.5061/dryad.xyz")), "10.5061/dryad.abc", "could not be verified")
        self.refused(Source("dryad"), "10.5061/dryad.wp-login.php", "A Dryad dataset DOI")  # Dryad would block us for this.

    def test_figshare(self):
        s = Source("figshare", [article(), article(1111, "https://other.example.edu")], article(), article(), [])
        page = s.search("The tidal OR marsh of an estuary", limit=2, page=4)
        self.assertEqual(s.requests[0], ("POST", "https://api.figshare.com/v2/articles/search", {
            "search_for": "tidal AND marsh AND estuary", "institution": 7, "page": 4, "page_size": 2}))
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"]], [1, 1, None])
        self.assertIsNone(self.confirmed(s, "https://hub.example.edu/articles/dataset/Tidal/7654321")["fileStatus"])
        self.assertEqual(self.confirmed(s, "10.1184/R1/7654321.v2")["id"], "7654321.v2")
        self.assertTrue(s.requests[-1][1].endswith("/v2/articles/7654321/versions/2"))
        s.search("one two three four five six seven eight nine ten eleven")
        self.assertEqual(s.requests[-1][2]["search_for"], '"one two three four five six seven eight nine ten eleven"')
        for flag in ("embargoed", "confidential"):
            found = self.confirmed(Source("figshare", article(**{"is_" + flag: True})),
                                   "https://hub.example.edu/articles/Tidal/7654321/2")
            self.assertEqual([found["id"], found["fileStatus"]], ["7654321.v2", flag])
        self.refused(Source("figshare", article(site="https://other.example.edu")), "7654321")
        for changes in ({"is_public": False}, {"published_date": None}, {"status": "draft"}):
            self.refused(Source("figshare", article(**changes)), "7654321")
        self.refused(Source("figshare", article(1111)), "7654321", "could not be verified")
        self.refused(Source("figshare", article()), "7654321.v1", "could not be verified")
        self.assertIn("DOI", Source("figshare").record("https://other.example.edu/articles/dataset/Tidal/7654321"))

    @mock.patch.object(finders, "take_turn")
    def test_escholarship(self, _):
        nodes = [paper("ab12cd3%d" % n) for n in range(7)]
        s = Source("escholarship", {"data": {"unit": {"items": {"total": 9, "nodes": nodes}}}}, {"data": {"item": paper()}})
        page = s.search('COVID-19 "x"%', limit=2, page=3)
        self.assertEqual([r["id"] for r in page["records"]], ["ab12cd34", "ab12cd35"])
        self.assertIn('unit(id:"ucx"){items(first:6,tags:["keyword:COVID-19 x"])', s.params()["query"])
        record = self.confirmed(s, "https://escholarship.org/uc/item/ab12cd34")
        self.assertEqual(record["url"], "https://escholarship.org/uc/item/ab12cd34")
        self.assertIn('item(id:"ark:/13030/qtab12cd34")', s.params()["query"])
        for bad in (paper(units=[{"id": "ucy_series", "parents": [{"id": "ucy"}]}]), paper(units=None),
                    paper(status="WITHDRAWN"), None):
            self.refused(Source("escholarship", {"data": {"item": bad}}), "qtab12cd34")
        self.refused(Source("escholarship", {"data": {"item": paper("zz12cd34")}}), "qtab12cd34", "could not be verified")
        self.assertIn("could not be verified", Source("escholarship", {"data": {"unit": None}}).search())
        # The server takes these words for a write command and would refuse them.
        self.assertIn("Use public keywords", Source("escholarship").search("Mutation (Biology)"))

    def test_princeton(self):
        row = {"id": "doi-10-34770-ab12-cd34", "attributes": {
            "title": "Tidal &amp; marsh", "genre_ssim": {"attributes": {"value": "Dataset"}}}}
        s = Source("datacommons", {"data": [row], "meta": {"pages": {"total_count": 7}}}, work())
        page = s.search(limit=1, page=2)
        self.assertEqual([page["records"][0]["title"], page["records"][0]["type"], page["reportedTotal"]],
                         ["Tidal & marsh", "Dataset", 7])
        self.assertEqual([s.params()["per_page"], s.params()["page"]], ["1", "2"])
        self.assertIn("withdrawn", page["warnings"][0])
        self.assertEqual(self.confirmed(s, "https://doi.org/10.34770/ab12-cd34")["doi"], "10.34770/ab12-cd34")
        self.assertTrue(s.requests[-1][1].endswith("/discovery/catalog/doi-10-34770-ab12-cd34/raw.json"))
        for state in ("withdrawn", "draft", "deletion_marker", None):
            self.refused(Source("datacommons", work(state)), "doi-10-34770-ab12-cd34")
        self.refused(Source("datacommons", work()), "10.34770/zz99", "could not be verified")
        # An unknown ID redirects to the site's "not found" page. Any other redirect is an outage or a challenge.
        s = Source("datacommons", (302, {"location": "https://dc.example.edu/discovery/errors/not_found"}, ""), work())
        self.refused(s, "10.34770/none-0000")
        self.confirmed(s, "10.34770/ab12-cd34")
        for place in ("/discovery/errors/network_error", "/challenge?destination=%2Fdiscovery", None):
            s = Source("datacommons", (302, {"location": place} if place else {}, ""))
            self.refused(s, "10.34770/ab12-cd34", "not available right now")
            self.assertIn("temporarily limited", s.search())

    def test_invenio(self):
        s = Source("invenio", {"hits": {"hits": [deposit(), deposit("zz1cd-2ef34", access={"record": "restricted"})], "total": 9}},
                   deposit())
        page = s.search("Tidal: marsh", limit=2, page=3)
        self.assertEqual(s.params(), {"q": "tidal marsh", "size": "2", "page": "3"})
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"]], [1, 1, 9])
        record = self.confirmed(s, "https://rdm.example.edu/records/AB1CD-2ef34")
        self.assertEqual(s.requests[-1][1], "https://rdm.example.edu/api/records/ab1cd-2ef34")
        self.assertEqual([record["url"], record["doi"], record["authors"], record["type"], record["summary"]],
                         ["https://rdm.example.edu/records/ab1cd-2ef34", "10.1234/x", ["Rivera, Ana"], "Dataset", "Notes"])
        for bad in (deposit(is_published=False), deposit(access={"record": "restricted"})):
            self.refused(Source("invenio", bad), "ab1cd-2ef34")
        self.refused(Source("invenio", deposit("zz1cd-2ef34")), "ab1cd-2ef34", "could not be verified")


class Limits(unittest.TestCase):
    def rests(self, source, first, message, hours=1):
        self.assertIn(message, first(source))
        self.assertIn("temporarily limited", source.search())
        self.assertIn("temporarily limited", source.record(UUID))
        self.assertEqual(len(source.requests), 1)
        self.assertAlmostEqual(source.options["client"].pause_until, core.now_ms() + hours * finders.HOUR, delta=60000)

    def test_a_refused_source_rests(self):
        page = "<html><title>Checking your browser</title></html>"
        search, lookup = Source.search, lambda source: source.record(UUID)
        for status, headers in ((403, {}), (302, {}), (200, {}), (202, {}), (405, {}), (406, {})):
            for first in (search, lookup):
                self.rests(Source("dspace", (status, headers, page)), first, "not available right now")
        for status in (401, 404):  # A missing search service is an outage, not an empty result.
            self.rests(Source("dspace", (status, {}, "")), search, "not available right now")
        for status, headers, hours in ((429, {}, 1), (503, {}, 1), (429, {"retry-after": "7200"}, 2)):
            for first in (search, lookup):
                self.rests(Source("dspace", (status, headers, "")), first, "temporarily limited", hours)

    def test_a_missing_or_hidden_record_does_not_stop_the_source(self):
        for status in (401, 404):
            s = Source("dspace", (status, {}, "{}"), item())
            self.assertIn("could not be confirmed", s.record(OTHER))
            self.assertEqual(s.record(UUID)["record"]["id"], UUID)

    def test_a_cached_record_is_not_shown_while_the_source_rests(self):
        s = Source("dspace", item(), (403, {}, ""))
        self.assertIsInstance(s.record(UUID), dict)
        s.search()
        self.assertIn("temporarily limited", s.record(UUID))

    def test_each_source_keeps_its_own_pace(self):
        for site, interval, expected in (("dspace", None, 2200), ("dryad", 5000, 5000), ("escholarship", 61000, 0)):
            campus = dict(SITES[site], id="campus", school="x", repository="y", **{"interval": interval} if interval else {})
            self.assertEqual(finders.options(campus)["client"].interval, expected)  # The shared count paces eScholarship.

    def test_the_server_watches_every_answer(self):
        refusal = core.Response(403, {}, [b""])
        with (mock.patch.object(core, "fetch", lambda *request: refusal), mock.patch.object(core, "serve") as serve,
              mock.patch.object(sys, "argv", ["finders.py", "101"])):
            finders.main()
            core.fetch("https://datadryad.org/", 0)
        self.assertGreater(serve.call_args[0][0]["client"].pause_until, core.now_ms())

    def test_long_author_lists_are_counted(self):
        many = ["Author %d" % n for n in range(45)]
        found = Source("dspace", item(metadata={"dc.title": [{"value": "Tidal"}], "dc.creator": [{"value": a} for a in many]}))
        record = found.record(UUID)["record"]
        self.assertEqual([len(record["authors"]), record["authorCount"]], [30, 45])

    def test_campuses_on_one_host_share_its_limit(self):
        empty = {"data": {"unit": {"items": {"total": 0, "nodes": []}}}}
        servers = [Source("escholarship", *replies) for replies in ([empty], [empty], [], [(403, {}, "")], [])]
        with mock.patch.object(finders, "TURNS", os.path.join(folder.name, "shared.sqlite")):
            now = core.now_ms()
            for wait, server, answer in ((0, 0, "count"), (0, 1, "count"), (60000, 2, "temporarily limited"),
                                         (62000, 3, "not available right now"), (3600000, 4, "temporarily limited")):
                with mock.patch.object(core, "now_ms", lambda: now + wait):
                    self.assertIn(answer, servers[server].search())
        self.assertEqual([len(s.requests) for s in servers], [1, 1, 0, 1, 0])
        with mock.patch.object(finders, "TURNS", "/dev/null/turns.sqlite"):  # Without a count, nothing is sent.
            self.assertIn("temporarily limited", servers[0].search())

    def test_a_held_campus_is_never_contacted(self):
        with mock.patch.dict(SITES["dspace"], hold="owner's hold"):
            s = Source("dspace")
            self.assertIn("on hold, so nothing was sent. owner's hold", s.search())
            self.assertIn("on hold", s.record(UUID))
        self.assertEqual(s.requests, [])

    def test_a_wrong_input_is_explained(self):
        for answer in (Source("figshare").search("tidal", limit=11), Source("figshare").search("tidal", page=26),
                       Source("figshare").record("x")):
            self.assertIn("for search, or one exact id for lookup. An item number, item URL or DOI", answer)
            self.assertNotIn("citation", answer)

    def test_nothing_private_or_empty_is_sent(self):
        for site in SITES:
            s = Source(site)
            for query in ("ana@example.edu", "https://example.edu/a", "password: x", "%"):
                self.assertIsInstance(s.search(query), str)
            self.assertEqual(s.requests, [])

    def test_bad_identifiers_are_never_looked_up(self):
        for site in SITES:
            for rid in ("../../x", "10.1234/a/../x", '10.1234/a" OR dsPersistentId:"x', "x" * 40, "https://evil.example/items/" + UUID, "1234/5?x=1", "a b",
                        '1234/5" OR handle:"1234/6'):
                s = Source(site)
                self.assertIsInstance(s.record(rid), str, (site, rid))
                self.assertEqual(s.requests, [], (site, rid))


class Acceptance(unittest.TestCase):
    """The live runner against scripted replies and a clock that only moves when it sleeps."""
    campus = dict(SITES["dataverse"], key="000", id="campus", school="Example University", repository="Example",
                  samples=[{"query": "tidal marsh", "id": "10.1234/abc", "title": "Tidal Marsh Survey"}])
    page = (200, {"content-type": "text/html"}, "<title>Tidal marsh survey - Example</title>")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name, value in (("RECEIPTS", folder.name), ("commit", lambda: "test")):
            patch = mock.patch.object(live_check, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.clock, self.requests, self.replies, self.saved = 1800000000.0, [], [], []

    def fetch(self, url, deadline, method="GET", body=None, headers=None):
        self.requests.append((self.clock, url, headers))
        self.saved.append(live_check.runs("000")[-1])
        reply = self.replies.pop(0)
        status, headers, text = reply if isinstance(reply, tuple) else (
            200, {"content-type": "application/json"}, json.dumps(reply))
        return core.Response(status, headers, [text.encode()])

    def sleep(self, seconds):
        self.clock += seconds

    def run_check(self, *replies, **campus):
        self.replies = list(replies)
        network = live_check.Network(lambda: self.clock, self.sleep, self.fetch)
        run = live_check.check(dict(self.campus, **campus), network)
        self.assertEqual(live_check.runs("000")[-1], json.loads(json.dumps(run)))
        return run

    def good(self):
        return hits(hit(), hit("10.1234/DEF")), version(), hits(hit("10.1234/DEF"), total=2), self.page

    def test_a_complete_run_passes(self):
        run = self.run_check(*self.good())
        self.assertEqual(run["checks"], dict.fromkeys(live_check.CHECKS, True), run.get("stopped"))
        self.assertTrue(run["qualified"])
        self.assertEqual(len(run["requests"]), 4)
        times = [t for t, _, _ in self.requests]
        self.assertTrue(all(b - a >= 2.2 for a, b in zip(times, times[1:])))
        self.assertEqual({h["User-Agent"] for _, _, h in self.requests}, {run["user_agent"]})  # The Finder's own name.
        # Every request is on file before it leaves, so a run that is cut off still counts.
        self.assertEqual([(len(r["requests"]), r["qualified"], r["stopped"]) for r in self.saved],
                         [(n, False, "cut off before the end") for n in (1, 2, 3, 4)])

    def test_anything_less_is_no_pass(self):
        search, lookup, second, page = self.good()
        kind = {"content-type": "text/html"}
        other = (200, kind, "<title>Another dataset</title><h2>Tidal marsh survey</h2><p>Tidal marsh survey</p>")
        longer = (200, kind, "<title>Tidal marsh surveys</title>")
        here = "https://data.example.edu/dataset.xhtml?persistentId=doi%3A10.1234%2FABC"
        for name, replies, missing in (
                ("other record", (hits(hit("10.1234/DEF")),), "known_record_found"),
                ("other title", (hits(hit(name="Renamed \ud835")),), "known_record_found"),  # Half a character.
                ("lookup differs", (search, version("10.1234/XYZ")), "search_and_lookup_match"),
                ("lookup renamed", (search, version(title="Tidal marsh"), second, page), "search_and_lookup_match"),
                ("page 2 is a stranger", (search, lookup, hits(hit("10.1234/XYZ"), total=2), page), "pagination_pass"),
                ("page 2 is empty", (search, lookup, hits(total=2), page), "pagination_pass"),
                ("same page twice", (search, lookup, hits(hit(), total=2), page), "pagination_pass"),
                ("page 2 skips one", (hits(hit(), hit("10.1234/DEF"), hit("10.1234/GHI")), lookup,
                                      hits(hit("10.1234/GHI"), total=3), page), "pagination_pass"),
                ("one result", (hits(hit()), lookup, page), "pagination_pass"),
                ("no landing page any more", (search, lookup, second, (404, kind, page[2])), "public_landing_title_match"),
                ("landing page asks for a sign-in", (search, lookup, second, (302, {"location": "https://id.example.edu/x"}, ""),
                                                     page), "public_landing_title_match"),
                ("wrong landing page", (search, lookup, second, other), "public_landing_title_match"),
                ("longer word on landing page", (search, lookup, second, longer), "public_landing_title_match"),
                ("challenged landing page", (search, lookup, second, (202, kind, page[2])), "public_landing_title_match"),
                ("landing page moved", (search, lookup, second, (302, {"location": "/challenge?token=x"}, ""), page),
                 "public_landing_title_match"),
                ("landing page loops", (search, lookup, second, (302, {"location": here}, ""), page),
                 "public_landing_title_match"),
                ("landing page without encryption", (search, lookup, second, (302, {"location": "http" + here[5:]}, ""), page),
                 "public_landing_title_match")):
            run = self.run_check(*replies)
            self.assertFalse(run["checks"][missing], name)
            self.assertFalse(run["qualified"], name)
            self.assertEqual(self.replies, [page] if page in replies[4:] else [], name)  # Nothing is sent after a stop.
            self.assertNotIn("token", json.dumps(run), name)
            self.assertEqual("rest_until" in run["requests"][-1], "landing" in name and "any more" not in name,
                             name)  # It may be a check for robots.
            self.clock += 7200

    def test_a_lookup_must_return_the_id_that_the_search_found(self):
        async def other(source, ask, rid):
            return {"id": "10.1234/DEF", "title": "Tidal marsh survey", "url": "https://data.example.edu/dataset/2"}
        with mock.patch.object(finders.Dataverse, "record", other):
            run = self.run_check(self.good()[0], *self.good()[2:])
        self.assertEqual([run["checks"]["search_and_lookup_match"], run["qualified"]], [False, False])

    def test_a_page_that_needs_a_person_is_not_opened(self):
        run = self.run_check(*self.good()[:3], landing_needs_a_person="a human check")
        self.assertEqual([len(run["requests"]), run["qualified"]], [3, False])
        self.assertIn("a human check", run["stopped"])

    def test_one_redirect_inside_the_site_is_followed(self):
        *replies, page = self.good()
        self.assertTrue(self.run_check(*replies, (302, {"location": "/dataset/1"}, ""), page)["qualified"])
        self.clock += 7200
        twice = [(302, {"location": "/dataset/%d" % n}, "") for n in (1, 2)]
        self.assertFalse(self.run_check(*replies, *twice)["qualified"])

    def test_requests_that_fail_are_counted(self):
        def broken(*request):
            raise TimeoutError
        with mock.patch.object(self, "fetch", broken):
            run = self.run_check()
        self.assertEqual([len(run["requests"]), run["requests"][0]["error"], run["qualified"]], [1, "TimeoutError: ", False])

    def test_a_refusal_rests_the_host(self):
        run = self.run_check((429, {"retry-after": "7200"}, ""))
        self.assertEqual([len(run["requests"]), run["qualified"]], [1, False])
        self.clock += 7000
        with self.assertRaisesRegex(live_check.Resting, "data.example.edu is resting until"):
            self.run_check()
        self.clock += 300
        self.assertTrue(self.run_check(*self.good())["qualified"])
        for reply in ((403, {}, ""), (401, {}, ""), (405, {}, ""), (302, {}, ""), (200, {}, "<title>Are you human?</title>"),
                      (429, {"retry-after": "9" * 18}, "")):
            self.clock += 7200
            self.assertIn("rest_until", self.run_check(reply)["requests"][0], reply)

    def test_hourly_limits_hold_across_runs(self):
        self.run_check(*self.good())
        with self.assertRaisesRegex(live_check.Later, "5 requests an hour to data.example.edu until"):
            self.run_check()
        for n in range(4):
            self.run_check(*self.good(), origin="https://data%d.example.edu" % n)
        with self.assertRaisesRegex(live_check.Later, "20 requests an hour") as later:
            self.run_check(origin="https://data9.example.edu")
        self.assertEqual(len(self.requests), 20)
        self.clock = later.exception.until - 2
        with self.assertRaises(live_check.Later):
            self.run_check(origin="https://data9.example.edu")
        self.clock = later.exception.until
        self.assertTrue(self.run_check(*self.good(), origin="https://data9.example.edu")["qualified"])
        self.assertGreater(self.requests[-4][0] - self.requests[3][0], 3600)

    def test_a_slow_source_keeps_its_own_pace(self):
        self.run_check(*self.good(), interval=31000)
        times = [t for t, _, _ in self.requests]
        self.assertTrue(all(b - a >= 31 for a, b in zip(times, times[1:])))

    def main(self, *argv):
        network, both = live_check.Network, [dict(self.campus, key=key) for key in ("000", "001")]
        with (mock.patch.object(finders, "campuses", lambda: both), mock.patch.object(sys, "argv", ["x", *argv]),
              mock.patch.object(live_check, "Network", lambda: network(lambda: self.clock, self.sleep, self.fetch)),
              mock.patch.object(live_check.time, "sleep", self.sleep), mock.patch.object(live_check.time, "time", lambda: self.clock),
              contextlib.redirect_stdout(io.StringIO()) as out):
            return live_check.main(), out.getvalue()

    def test_a_waiting_run_finishes_every_campus(self):
        self.replies = [*self.good(), *self.good()]
        code, text = self.main("--wait", "000", "001")
        self.assertEqual([code, text.count("PASS"), text.count("waiting: no room")], [0, 2, 1], text)
        self.assertEqual([len(live_check.runs(key)) for key in ("000", "001")], [1, 1])
        self.assertGreater(self.requests[4][0] - self.requests[0][0], 3600)

    def test_a_refusal_is_never_waited_out(self):
        self.replies = [(403, {}, "")]
        code, text = self.main("--wait", "000", "001")
        self.assertEqual([code, len(self.requests)], [1, 1], text)
        self.assertIn("001  not run: data.example.edu is resting until", text)

    def test_the_overview_shows_runs_of_the_current_finder_only(self):
        self.run_check(*self.good())
        self.assertIn("000  Example University: PASS", self.main()[1])
        self.campus = dict(self.campus, id="other_finder", hold="owner's hold")
        self.assertIn("000  Example University: not run. owner's hold", self.main()[1])

    def test_only_one_runner_at_a_time(self):
        import fcntl
        lock = os.open(live_check.RECEIPTS, os.O_RDONLY)
        self.addCleanup(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX)
        with mock.patch.object(sys, "argv", ["x", "000"]), self.assertRaisesRegex(SystemExit, "Another live check"):
            live_check.main()

    def test_a_hold_added_during_a_wait_counts(self):
        states = [[self.campus], [dict(self.campus, hold="owner's hold")]]
        with (mock.patch.object(finders, "campuses", lambda: states.pop(0)), mock.patch.object(live_check.time, "sleep"),
              mock.patch.object(live_check, "check", side_effect=live_check.Later("no room", 0)),
              mock.patch.object(sys, "argv", ["x", "--wait", "000"]), contextlib.redirect_stdout(io.StringIO()) as out):
            self.assertEqual(live_check.main(), 1)
        self.assertIn("skipped: owner's hold", out.getvalue())

    def test_held_campuses_are_skipped(self):
        held = dict(self.campus, hold="owner's hold")
        with (mock.patch.object(finders, "campuses", lambda: [held]), mock.patch.object(sys, "argv", ["x", "000"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            self.assertEqual(live_check.main(), 1)
        self.assertIn("skipped: owner's hold", out.getvalue())
        self.assertEqual(live_check.runs("000"), [])


class Campuses(unittest.TestCase):
    campuses = finders.campuses()

    def test_roster(self):
        self.assertEqual(len(self.campuses), 29)
        for field in ("key", "id", "school"):
            values = [c[field] for c in self.campuses]
            self.assertEqual(len(set(values)), 29, field)
        for c in self.campuses:
            self.assertTrue(c.get("kind") in finders.KINDS or c.get("blocked"), c["key"])
            self.assertTrue(os.path.exists(os.path.join(HERE, c["incident"])), c["incident"])

    def test_every_server_lists_two_read_only_tools_offline(self):
        ready = [c for c in self.campuses if c.get("kind") in finders.KINDS]
        self.assertTrue(ready)
        talk = "".join(json.dumps({"jsonrpc": "2.0", "id": n, "method": m, "params": {}}) + "\n"
                       for n, m in enumerate(("initialize", "tools/list")))
        jobs = [(c, subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "finders.py"), c["key"]], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)) for c in ready]
        for campus, job in jobs:
            lines = job.communicate(talk, timeout=60)[0].splitlines()
            tools = json.loads(lines[1])["result"]["tools"]
            self.assertEqual([t["name"] for t in tools], [campus["id"] + "_search", campus["id"] + "_record"])
            for tool in tools:
                self.assertTrue(tool["description"].endswith(campus.get("terms", "")))
                self.assertLessEqual(len(tool["name"]), 64)
                self.assertTrue(tool["annotations"]["readOnlyHint"])
                self.assertFalse(tool["annotations"]["destructiveHint"])

    def test_samples_are_valid_identifiers(self):
        for c in self.campuses:
            if c.get("kind") in finders.KINDS:
                source = finders.KINDS[c["kind"]](c)
                for sample in c["samples"]:
                    if sample.get("id"):
                        self.assertTrue(source.normalize(sample["id"]), sample)


if __name__ == "__main__":
    unittest.main()
