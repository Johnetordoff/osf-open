#!/usr/bin/env python3
"""Offline tests for the R1 recovery Finders. Synthetic records only; no network."""
import asyncio
import contextlib
import io
import itertools
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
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
folder, numbers = tempfile.TemporaryDirectory(), itertools.count()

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
    "rucore": {"kind": "rucore", "origin": "https://ru.example.edu", "portal": "ETD", "collections": ["c1", "c2"]},
    "alma": {"kind": "alma", "origin": "https://lib.example.edu", "library": "01X_INST", "within": "alma.iepa_pid==61",
             "pages": "https://search.example.edu/fulldisplay?vid=01X&docid=alma"},
}


def item(rid=UUID, owners=(), **changes):
    owner = None
    for name in reversed(owners):
        owner = {"uuid": name, "_embedded": {"parentCommunity": owner}}
    return dict({"_embedded": {"owningCollection": owner}, "uuid": rid, "handle": "1234/5", "name": "Tidal marsh survey", "type": "item", "inArchive": True,
                 "discoverable": True, "withdrawn": False, "metadata": {
                     "dc.title": [{"value": "Tidal marsh survey"}], "dc.contributor.author": [{"value": "Rivera, A."}],
                     "dc.date.issued": [{"value": "2020"}], "dc.type": [{"value": "Dataset"}],
                     "dc.description.abstract": [{"value": "Notes"}],
                     "dc.identifier.uri": [{"value": "https://doi.org/10.1234/abc"}]}}, **changes)


def dspace(*items, total=None):
    found = {"page": {"totalElements": len(items) if total is None else total}}
    if items:
        found["_embedded"] = {"objects": [{"_embedded": {"indexableObject": x}} for x in items]}
    return {"_embedded": {"searchResult": found}}


def hit(doi="10.1234/ABC", **changes):
    return dict({"type": "dataset", "name": "Tidal marsh survey", "global_id": "doi:" + doi,
                 "published_at": "2020-01-02T00:00:00Z", "authors": ["Rivera, A."], "description": "Notes"}, **changes)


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
            {"typeName": "dsDescription", "value": [{"dsDescriptionValue": {"value": "Notes"}}]},
            {"typeName": "author", "value": [{"authorName": {"value": "Rivera, A."}}]}]}}}}


def dataset(ror=ROR, **changes):
    return dict({"identifier": "doi:10.5061/dryad.abc", "title": "Tidal marsh survey", "visibility": "public",
                 "curationStatus": "Published", "publicationDate": "2020-01-02", "abstract": "Notes", "versionNumber": 3,
                 "authors": [
                     {"firstName": "Ana", "lastName": "Rivera", "email": "ana@example.edu",
                      "affiliationROR": "https://ror.org/other", "affiliations": [{"identifier": ror}]}]}, **changes)


def article(rid=7654321, site="https://hub.example.edu", **changes):
    return dict({"id": rid, "title": "Tidal marsh survey", "doi": "10.1184/R1/%d.v2" % rid, "version": 2,
                 "url_public_html": site + "/articles/dataset/Tidal/%d" % rid, "published_date": "2020-01-02",
                 "authors": [{"full_name": "Rivera, A."}], "defined_type_name": "Dataset", "description": "Notes"}, **changes)


def paper(rid="ab12cd34", **changes):
    return dict({"id": "ark:/13030/qt" + rid, "status": "PUBLISHED", "title": "Tidal marsh survey",
                 "published": "2020-01-02", "authors": {"total": 1, "nodes": [{"name": "Rivera, A."}]},
                 "units": [{"id": "ucy_series", "parents": [{"id": "ucy_dept", "parents": [{"id": "ucy"}]}]},
                           {"id": "ucx_series", "parents": [{"id": "ucx_dept", "parents": [{"id": "ucx"}]}]}]}, **changes)


def work(state="approved"):
    return {"id": "doi-10-34770-ab12-cd34", "state_ssi": state, "title_tesim": ["Tidal marsh survey"],
            "uri_ssim": ["https://example.edu/x", "https://doi.org/10.34770/ab12-cd34"], "author_tesim": ["Rivera, A."],
            "issue_date_ssim": ["2020"], "version_number_ssi": "2", "genre_ssim": ["Dataset"], "description_tsim": ["Notes"]}


def catalog_row():
    return {"id": "doi-10-34770-ab12-cd34", "attributes": {
        "title": "Tidal marsh survey", "issue_date_ssim": {"attributes": {"value": "2020"}},
        "genre_ssim": {"attributes": {"value": "Dataset"}}}}


def deposit(rid="ab1cd-2ef34", **changes):
    return dict({"id": rid, "is_published": True, "access": {"record": "public"}, "pids": {"doi": {"identifier": "10.1234/x"}},
                 "metadata": {"title": "Tidal marsh survey", "publication_date": "2020", "description": "<p>Notes</p>",
                              "resource_type": {"title": {"en": "Dataset"}},
                              "creators": [{"person_or_org": {"name": "Rivera, Ana"}}]}}, **changes)


def thesis(number=74700, collection="c1", **changes):
    return dict({"@attributes": {"recordid": "rutgers-lib:%d" % number},
                 "metadata": {"titleInfo": {"display": "Tidal marsh survey"}, "dateDegree": {"display": "2020-05"},
                              "abstract": {"display": "Notes"}},
                 "metatags": {"citation_author": "Rivera, Ana", "citation_doi": "doi:10.1234/abc",
                              "citation_dissertation_name": "Ph.D."},
                 "system": {"partOf": [{"@attributes": {"id": i}} for i in ("", "all", collection)]}}, **changes)


def theses(*rows, total=None):
    """The site writes a list only for two or more results, and leaves the field out for none."""
    found = {"@attributes": {"start": "1", "total": str(len(rows) if total is None else total)}}
    if rows:
        found["result"] = list(rows) if len(rows) > 1 else rows[0]
    return {"@attributes": {"version": "0.3"}, "results": found}


def book(number=9912345678, title="<title>Tidal marsh survey</title>", dates="<dateIssued>2020</dateIssued>"):
    """A thesis as a library sends it. The number inside the description is the library's own business."""
    return ("""<record><recordData><mods xmlns="http://www.loc.gov/mods/v3">
        <relatedItem><titleInfo><title>Host</title></titleInfo><name type="personal" usage="primary"><namePart>Host, H.</namePart></name>
          <originInfo><dateIssued>1901</dateIssued></originInfo><abstract>Host</abstract></relatedItem>
        <titleInfo type="alternative"><title>Marsh report</title></titleInfo><titleInfo>%s</titleInfo>
        <name type="personal"><namePart>Lee, B.</namePart><role><roleTerm>thesis advisor.</roleTerm></role></name>
        <name type="personal" usage="primary"><namePart>Rivera, Ana</namePart><namePart type="date">1990-</namePart>
          <role><roleTerm>author.</roleTerm></role></name>
        <name type="corporate" usage="primary"><namePart>Example University</namePart></name>
        <accessCondition type="use and reproduction">Copyright</accessCondition>
        <accessCondition type="restriction on access">No embargo</accessCondition>
        <originInfo>%s</originInfo><abstract>Notes</abstract><recordInfo><recordIdentifier>5</recordIdentifier></recordInfo>
        </mods></recordData><recordIdentifier>%s</recordIdentifier></record>""" % (title, dates, number))


def books(*rows, total=None, more=""):
    return ("""<?xml version="1.0"?><searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><numberOfRecords>%s</numberOfRecords>
        <records>%s</records>%s</searchRetrieveResponse>""" % (len(rows) if total is None else total, "".join(rows), more))


class Source:
    """One campus with scripted replies: each reply is JSON data, other text, or (status, headers, text)."""

    def __init__(self, site, *replies, turns=None):
        self.turns = turns or os.path.join(folder.name, "turns-%d.sqlite" % next(numbers))
        self.options = finders.options(dict(SITES[site], key="000", id="campus", school="Example University",
                                            repository="Example Repository", interval=0))
        self.replies, self.requests = list(replies), []

    def fetch(self, url, deadline, method="GET", body=None, headers=None):
        self.requests.append((method, url, json.loads(body) if body else None))
        reply = self.replies.pop(0)
        status, headers, text = reply if isinstance(reply, tuple) else (
            200, {}, reply if isinstance(reply, str) else json.dumps(reply))
        return core.Response(status, headers, [text.encode()[:99], text.encode()[99:]])  # A long answer comes in pieces.

    def call(self, tool, **args):
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "campus_" + tool, "arguments": args}}
        with (mock.patch.object(core, "fetch", finders.watched(self.fetch, self.options["client"])),
              mock.patch.object(finders, "TURNS", self.turns)):
            answer = asyncio.run(core.dispatcher(self.options)(message))["result"]
        return answer.get("structuredContent") or answer["content"][0]["text"]

    def search(self, query="tidal marsh", **args):
        return self.call("search", query=query, **args)

    def record(self, rid):
        return self.call("record", id=rid)

    def params(self, index=-1):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.requests[index][1]).query))


# One made-up record per kind of repository: the search reply, the lookup reply, its ID, and what a user must see.
SAME = {"title": "Tidal marsh survey", "authors": ["Rivera, A."], "authorCount": 1, "summary": "Notes"}
RECORDS = {
    "dspace": (dspace(item()), item(), UUID, dict(
        SAME, url="https://ir.example.edu/items/" + UUID, handle="1234/5", permalink="https://hdl.handle.net/1234/5",
        doi="10.1234/abc", date="2020", type="Dataset")),
    "dataverse": (hits(hit(published_at="2020-01-02")), version(), "10.1234/ABC", dict(
        SAME, url="https://data.example.edu/dataset.xhtml?persistentId=doi%3A10.1234%2FABC", doi="10.1234/ABC",
        permalink="https://doi.org/10.1234/ABC", date="2020-01-02", version="1.0")),
    "dryad": ({"total": 1, "_embedded": {"stash:datasets": [dataset()]}}, dataset(), "10.5061/dryad.abc", dict(
        SAME, url="https://datadryad.org/dataset/doi:10.5061/dryad.abc", doi="10.5061/dryad.abc", authors=["Ana Rivera"],
        permalink="https://doi.org/10.5061/dryad.abc", date="2020-01-02", version=3, status="Published")),
    "figshare": ([article()], article(), "7654321", dict(
        SAME, url="https://hub.example.edu/articles/dataset/Tidal/7654321", doi="10.1184/R1/7654321.v2", version=2,
        permalink="https://doi.org/10.1184/R1/7654321.v2", date="2020-01-02", fileStatus=None, type="Dataset")),
    "escholarship": ({"data": {"unit": {"items": {"total": 1, "nodes": [paper()]}}}}, {"data": {"item": paper()}}, "ab12cd34", {
        "title": "Tidal marsh survey", "url": "https://escholarship.org/uc/item/ab12cd34", "authors": ["Rivera, A."],
        "authorCount": 1, "date": "2020-01-02"}),
    "datacommons": ({"data": [catalog_row()], "meta": {"pages": {"total_count": 1}}}, work(), "doi-10-34770-ab12-cd34", dict(
        SAME, url="https://dc.example.edu/discovery/catalog/doi-10-34770-ab12-cd34", doi="10.34770/ab12-cd34",
        permalink="https://doi.org/10.34770/ab12-cd34", date="2020", version="2", type="Dataset")),
    "invenio": ({"hits": {"hits": [deposit()], "total": 1}}, deposit(), "ab1cd-2ef34", dict(
        SAME, url="https://rdm.example.edu/records/ab1cd-2ef34", doi="10.1234/x", authors=["Rivera, Ana"],
        permalink="https://doi.org/10.1234/x", date="2020", type="Dataset")),
    "rucore": (theses(thesis()), theses(thesis()), "rutgers-lib:74700", dict(
        SAME, url="https://ru.example.edu/rutgers-lib/74700/", doi="10.1234/abc", authors=["Rivera, Ana"],
        permalink="https://doi.org/10.1234/abc", date="2020-05", type="Ph.D.")),
    "alma": (books(book()), books(book()), "9912345678", dict(
        SAME, url="https://search.example.edu/fulldisplay?vid=01X&docid=alma9912345678", authors=["Rivera, Ana"], date="2020",
        fileStatus="No embargo")),
}


class Adapters(unittest.TestCase):
    maxDiff = None

    @mock.patch.object(finders, "take_turn", return_value=0)
    def test_every_field_that_a_user_sees(self, _):
        self.assertEqual(set(RECORDS), set(finders.KINDS))
        for site, (found, one, rid, expected) in RECORDS.items():
            s, expected = Source(site, found, one), dict(expected, id=rid)
            page, answer = s.search(), s.record(rid)
            self.assertEqual(answer["record"], expected, site)
            self.assertEqual({k: v for k, v in expected.items() if k in page["records"][0]}, page["records"][0], site)
            self.assertEqual([page["repository"], page["page"], page["limit"], answer["repository"], answer["lookup"]["cacheHit"]],
                             ["Example Repository (Example University)", 1, 5, "Example Repository (Example University)", False])

    @mock.patch.object(finders, "take_turn", return_value=0)
    def test_long_and_empty_fields(self, _):
        def swapped(reply, **changes):
            xml = isinstance(reply, str)
            text = reply if xml else json.dumps(reply)
            for old, new in changes.items():
                text = text.replace(">%s<" % old, ">%s<" % (new or "")) if xml else text.replace(json.dumps(old), json.dumps(new))
            return text if xml else json.loads(text)
        long = {k: k + "x" * 3000 for k in ("Tidal marsh survey", "Notes", "<p>Notes</p>", "Dataset", "Ph.D.", "Rivera, A.",
                                            "Rivera, Ana", "Rivera", "2020", "2020-05", "2020-01-02")}
        most = {"title": 500, "summary": 1400, "type": 80, "date": 40}
        for site, (found, one, rid, expected) in RECORDS.items():
            s = Source(site, swapped(found, **long), swapped(one, **long))
            for record in (s.search()["records"][0], s.record(rid)["record"]):
                for field in set(most) & set(record):
                    self.assertTrue(record[field].startswith(expected[field]), (site, field))
                    self.assertLessEqual(len(record[field]), most[field], (site, field))
                self.assertLessEqual(max(map(len, record.get("authors", [""]))), 160, site)
            blank = {k: None for k in ("Notes", "<p>Notes</p>", "Dataset", "Ph.D.", "Rivera, A.", "Rivera, Ana")}
            record = Source(site, swapped(one, **blank)).record(rid)["record"]
            self.assertEqual([record.get("summary"), record.get("type")], [None, None], site)
            for title in (None, "", " "):  # A record without a title is a broken reply.
                s = Source(site, swapped(found, **{"Tidal marsh survey": title}), swapped(one, **{"Tidal marsh survey": title}))
                self.assertIn("could not be verified", s.search(), site)
                self.refused(s, rid, "could not be verified")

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
        for site, broken in (("dspace", {}), ("dspace", dspace(total=3)), ("dataverse", {"status": "OK", "data": {}}),
                             ("rucore", {"@attributes": {}})):
            self.assertIn("could not be verified", Source(site, broken).search())  # Not an empty result.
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

    def test_dspace_leaves_out_another_university_by_its_community(self):
        with mock.patch.dict(SITES["dspace"], without=COMMUNITY):
            s = Source("dspace", dspace(item()), item(owners=("collection", "department")), dspace(item()),
                       item(owners=("collection", "department")))
            self.assertEqual(s.search()["count"], 1)
            self.assertEqual(s.params()["query"], 'tidal marsh AND NOT location.comm:"' + COMMUNITY + '"')
            self.confirmed(s, UUID)
            self.assertIn("?embed=owningCollection/parentCommunity/", s.requests[-1][1])
            self.confirmed(s, "1234/5")
            for owners in (("collection", "department", COMMUNITY), ()):
                self.refused(Source("dspace", item(owners=owners)), UUID)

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
                                      "start": "10"})
        record = self.confirmed(s, "https://doi.org/10.1234/ABC")
        self.assertIn("/versions/:latest-published?persistentId=doi%3A10.1234%2FABC", s.requests[-1][1])
        self.assertEqual([record["version"], record["authors"]], ["1.0", ["Rivera, A."]])
        self.assertEqual(finders.Dataverse(SITES["dataverse"]).normalize(record["url"]), "10.1234/ABC")
        for url in (record["url"].replace("data.", "other."), record["url"].replace("dataset.", "file."),
                    "https://data.example.edu/dataset.xhtml"):
            self.assertIn("A dataset DOI", Source("dataverse").record(url))
        self.assertIn("could not be verified", Source("dataverse", {"status": "ERROR", "data": hits(hit())["data"]}).search())
        self.refused(Source("dataverse", version(state="DEACCESSIONED")), "10.1234/ABC")
        self.refused(Source("dataverse", version("10.1234/XYZ")), "10.1234/ABC", "could not be verified")
        with mock.patch.dict(SITES["dataverse"], dois=["10.1234/A", "10.9999/"]):
            s = Source("dataverse", version(), hits(hit(), hit("10.1234/XYZ")))
            self.assertIn("A dataset DOI from this repository", s.record("10.1234/XYZ"))
            self.assertEqual(s.requests, [])
            self.confirmed(s, "10.1234/abc")
            self.assertEqual([s.search()["count"], len(s.requests)], [1, 2])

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
        with mock.patch.dict(SITES["collection"], without="Other"):  # A separate college with its own collection.
            s = Source("collection", hits(hit(), hit(identifier_of_dataverse="Other")), version(owners=("campus", "root")))
            self.assertEqual(s.search()["count"], 1)
            self.assertIn("&fq=isHarvested%3Afalse&", s.requests[0][1])
            self.assertIn("&fq=-identifierOfDataverse%3AOther", s.requests[0][1])
            self.confirmed(s, "10.1234/ABC")
            self.refused(Source("collection", version(owners=("other", "campus", "root"))), "10.1234/ABC")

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
        for authors in ([{"lastName": "Lee", "affiliationROR": ROR}, {"lastName": "Rivera"}],  # One from here is enough.
                        [{"lastName": "Lee", "affiliations": [{"identifier": ROR}, {"identifier": "https://ror.org/x"}]}]):
            self.confirmed(Source("dryad", dataset(authors=authors)), "10.5061/dryad.abc")
        for status in ("Embargoed", "Curation"):  # Public, and the status says why to look twice.
            found = self.confirmed(Source("dryad", dataset(curationStatus=status)), "10.5061/dryad.abc")
            self.assertEqual(found["status"], status)
        for bad in (dataset("https://ror.org/x"), dataset(visibility="restricted"), dataset(visibility=None),
                    dataset(curationStatus="Withdrawn"), dataset(curationStatus="Retracted"),
                    {"identifier": "doi:10.5061/dryad.abc", "message": "Identifier cannot be viewed."}):
            self.refused(Source("dryad", bad), "10.5061/dryad.abc")
        self.refused(Source("dryad", dataset(identifier="doi:10.5061/dryad.xyz")), "10.5061/dryad.abc", "could not be verified")
        for name in ("x.php", "wp-x", "wordpress"):  # Dryad would block us for these.
            self.refused(Source("dryad"), "10.5061/dryad." + name, "A Dryad dataset DOI")

    def test_figshare(self):
        s = Source("figshare", [article(), article(1111, "https://other.example.edu")], article(), article(), [])
        page = s.search("The tidal OR marsh of an estuary", limit=2, page=4)
        self.assertEqual(s.requests[0], ("POST", "https://api.figshare.com/v2/articles/search", {
            "search_for": ":search_term: tidal AND :search_term: marsh AND :search_term: estuary", "institution": 7, "page": 4, "page_size": 2}))
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"]], [1, 1, None])
        self.assertIsNone(self.confirmed(s, "https://hub.example.edu/articles/dataset/Tidal/7654321")["fileStatus"])
        self.assertEqual(self.confirmed(s, "10.1184/R1/7654321.v2")["id"], "7654321.v2")
        self.assertTrue(s.requests[-1][1].endswith("/v2/articles/7654321/versions/2"))
        s.search("one two three four five six seven eight nine ten eleven twelve")
        self.assertEqual(s.requests[-1][2]["search_for"].count(" AND "), 10)  # Figshare allows no more.
        self.assertTrue(s.requests[-1][2]["search_for"].endswith(" AND :search_term: ten AND :search_term: eleven"))
        s = Source("figshare", [], [])
        s.search("Tidal marsh ... et al. ___")  # Dots and lines are no words, and a dot makes no word longer.
        self.assertEqual(s.requests[-1][2]["search_for"], ":search_term: tidal AND :search_term: marsh")
        s.search("to be ...")
        self.assertEqual(s.requests[-1][2]["search_for"], ":search_term: to AND :search_term: be")
        self.assertIn("Use public keywords", s.search("___"))
        s = Source("figshare", [], [])
        s.search("Zoé's marsh")
        self.assertEqual(s.requests[-1][2]["search_for"], ":search_term: zoé AND :search_term: marsh")
        s.search("to be or not")  # There are no other words, so these are sent.
        self.assertEqual(s.requests[-1][2]["search_for"], ":search_term: to AND :search_term: be AND :search_term: or AND :search_term: not")
        s = Source("figshare", [])
        s.search("and are but for into not such that the their then there these they this was will with marsh")
        self.assertEqual(s.requests[-1][2]["search_for"], ":search_term: marsh")  # Each common word is left out.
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

    @mock.patch.object(finders, "take_turn", return_value=0)
    def test_escholarship(self, _):
        nodes = [paper("ab12cd3%d" % n) for n in range(7)]
        s = Source("escholarship", {"data": {"unit": {"items": {"total": 9, "nodes": nodes}}}}, {"data": {"item": paper()}})
        page = s.search('COVID-19 "x"%', limit=2, page=3)
        self.assertEqual([r["id"] for r in page["records"]], ["ab12cd34", "ab12cd35"])
        self.assertIn('unit(id:"ucx"){items(first:6,tags:["keyword:COVID-19 x"])', s.params()["query"])
        several = Source("escholarship", {"data": {"unit": {"items": {"total": 0, "nodes": []}}}})
        several.search("tidal marsh, nursing students,")
        self.assertIn('tags:["keyword:tidal marsh","keyword:nursing students"]', several.params()["query"])
        self.assertIn("Use public keywords", Source("escholarship").search(' , "'))
        for total, page, told in ((9, 1, True), (9, 2, True), (9, 3, False), (0, 1, False)):  # Five to a page.
            none = Source("escholarship", {"data": {"unit": {"items": {"total": total, "nodes": []}}}}).search(page=page)
            self.assertEqual([none["count"], none["warnings"]],
                             [0, ["The repository counts 9 results, but none could be shown on this page."] * told])
        record = self.confirmed(s, "https://escholarship.org/uc/item/ab12cd34")
        self.assertEqual(record["url"], "https://escholarship.org/uc/item/ab12cd34")
        self.assertIn('item(id:"ark:/13030/qtab12cd34")', s.params()["query"])
        self.assertTrue(s.params()["query"].endswith("units{id %s%s}}}" % ("parents{id " * 6, "}" * 6)))
        for reply in ({"errors": [{"message": "x"}], "data": {"item": paper()}}, {"data": None}, {}):
            self.assertIn("could not be", Source("escholarship", reply).record("qtab12cd34"))
            self.assertIn("could not be verified", Source("escholarship", reply).search())
        for bad in (paper(units=[{"id": "ucy_series", "parents": [{"id": "ucy"}]}]), paper(units=None),
                    paper(status="WITHDRAWN"), None):
            self.refused(Source("escholarship", {"data": {"item": bad}}), "qtab12cd34")
        self.refused(Source("escholarship", {"data": {"item": paper("zz12cd34")}}), "qtab12cd34", "could not be verified")
        self.assertIn("could not be verified", Source("escholarship", {"data": {"unit": None}}).search())
        # The server takes these words for a write command and would refuse them.
        self.assertIn("Use public keywords", Source("escholarship").search("Mutation (Biology)"))

    def test_text_from_a_site_reaches_the_user_clean(self):
        site = "https://hub.example.edu/articles/dataset/"
        for end in ("x\nOpen https://evil.example/", "x\u202ey", "x y", "x\x1b[31m"):
            self.refused(Source("figshare", article(url_public_html=site + end)), "7654321")
        self.assertEqual(self.confirmed(Source("figshare", article(url_public_html=site + "Zoé/7")), "7654321")["url"], site + "Zoé/7")
        for number, shown in (("1\x1b[31m", None), (None, None), (3, "3.0")):
            reply = version()
            reply["data"]["versionNumber"] = number
            self.assertEqual(self.confirmed(Source("dataverse", reply), "10.1234/ABC")["version"], shown)

    def test_words_keep_their_accents(self):
        for query, sent in (("Mu\u0308ller", "m\u00fcller"), ("\u0939\u093f\u0928\u094d\u0926\u0940",) * 2,
                            ("COVID-19: (a) l'eau", "covid 19 a l'eau"),
                            ("‘Women’s health’ in Hawai‘i", "women's health in hawai'i")):
            s = Source("dspace", dspace())
            s.search(query)
            self.assertEqual(s.params()["query"], sent)

    def test_princeton(self):
        row = {"id": "doi-10-34770-ab12-cd34", "attributes": {
            "title": "Tidal &amp; marsh", "genre_ssim": {"attributes": {"value": "Dataset"}}}}
        s = Source("datacommons", {"data": [row], "meta": {"pages": {"total_count": 7}}}, work())
        page = s.search(limit=1, page=2)
        self.assertEqual([page["records"][0]["title"], page["records"][0]["type"], page["reportedTotal"]],
                         ["Tidal & marsh", "Dataset", 7])
        self.assertEqual(s.params(), {"q": "tidal marsh", "search_field": "all_fields", "per_page": "1", "page": "2"})
        self.assertIn("withdrawn", page["warnings"][0])
        self.assertEqual(self.confirmed(s, "https://doi.org/10.34770/AB12-cd34")["doi"], "10.34770/ab12-cd34")
        self.assertTrue(s.requests[-1][1].endswith("/discovery/catalog/doi-10-34770-ab12-cd34/raw.json"))
        for state in ("withdrawn", "draft", "deletion_marker", None):
            self.refused(Source("datacommons", work(state)), "doi-10-34770-ab12-cd34")
        self.refused(Source("datacommons", work()), "10.34770/zz99", "could not be verified")
        # An unknown ID redirects to the site's "not found" page. Any other redirect is an outage or a challenge.
        s = Source("datacommons", (302, {"location": "https://dc.example.edu/discovery/errors/not_found"}, ""), work())
        self.refused(s, "10.34770/none-0000")
        self.confirmed(s, "10.34770/ab12-cd34")
        self.refused(Source("datacommons", (200, {}, "<title>Are you human?</title>")), "10.34770/ab12-cd34", "not available right now")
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
        for bad in (deposit(is_published=False), deposit(is_published=None), deposit(access={"record": "restricted"})):
            self.refused(Source("invenio", bad), "ab1cd-2ef34")
        self.refused(Source("invenio", deposit("zz1cd-2ef34")), "ab1cd-2ef34", "could not be verified")
        with mock.patch.dict(SITES["invenio"], note="Authors can be from anywhere."):  # What one campus must tell.
            page = Source("invenio", {"hits": {"hits": [deposit()], "total": 1}}).search()
            self.assertEqual(page["warnings"], ["Authors can be from anywhere."])

    def test_rutgers(self):
        s = Source("rucore", theses(thesis(), thesis(5, "newark"), thesis(6), total=12), theses(thesis()), theses(),
                   theses(thesis()))
        page = s.search("Tidal and marsh", limit=2, page=3)
        self.assertEqual([page["reportedTotal"], page["count"], page["omittedCount"], page["hasMore"]], [12, 1, 0, True])
        self.assertEqual(page["warnings"], [finders.RUcore.note])
        self.assertEqual({k: page["records"][0][k] for k in ("id", "url", "doi", "authors", "date", "type")}, {
            "id": "rutgers-lib:74700", "url": "https://ru.example.edu/rutgers-lib/74700/", "doi": "10.1234/abc",
            "authors": ["Rivera, Ana"], "date": "2020-05", "type": "Ph.D."})
        self.assertEqual(s.params(), {
            "key": "ETD", "q1": "tidal marsh", "q1field": "object", "orderby": "relevance", "numresults": "10",
            "start": "5", "output": "json"})
        self.assertEqual([s.search()["count"], s.search()["count"]], [1, 0])
        self.confirmed(s, "https://ru.example.edu/rutgers-lib/74700/")
        self.assertEqual(s.params(), {"key": "ETD", "id[]": "rutgers-lib:74700", "output": "json"})
        self.assertIn("public keywords", s.search("and or not"))
        self.assertEqual(len(s.requests), 4)

    def test_rutgers_leaves_out_other_campuses(self):
        newark, unnamed = thesis(5, "newark"), thesis(6, system={"partOf": {"@attributes": {"id": ["c1"]}}})
        single = thesis(7, system={"partOf": {"@attributes": {"id": "c2"}}})
        s = Source("rucore", theses(newark, newark, total=30), theses(newark, unnamed, single), theses(unnamed))
        page = s.search()  # A page of other campuses' theses is empty, but it is not the end.
        self.assertEqual([page["count"], page["omittedCount"], page["reportedTotal"], page["hasMore"]], [0, 0, 30, True])
        page = s.search()
        self.assertEqual([[r["id"] for r in page["records"]], page["omittedCount"]], [["rutgers-lib:7"], 1])
        self.assertIn("could not be verified", s.search())

    def test_rutgers_refuses_other_campuses_and_other_records(self):
        for reply in (theses(thesis(collection="newark")), theses(), theses(thesis(), thesis()), theses(thesis(system={}))):
            self.refused(Source("rucore", reply), "rutgers-lib:74700")
        for reply in (theses(thesis(5)), {"error": "maintenance"}):
            self.refused(Source("rucore", reply), "rutgers-lib:74700", "could not be verified")

    def test_library_catalog(self):
        long = "<nonSort>The</nonSort><title>marsh</title><subTitle>a tidal survey</subTitle>"
        s = Source("alma", books(book(), book(9912345679, long), total=12345), books(book(9912345679, long)), books(book()))
        page = s.search('Tidal: "marsh" OR title=*', limit=2, page=4)
        inside = "alma.iepa_pid==61 and alma.mms_tagSuppressed=false and "
        self.assertEqual(s.params(), {"version": "1.2", "operation": "searchRetrieve", "recordSchema": "mods", "startRecord": "7",
                                      "maximumRecords": "2", "query": inside + 'alma.all_for_ui all "tidal marsh or title"'})
        self.assertTrue(s.requests[-1][1].startswith("https://lib.example.edu/view/sru/01X_INST?version=1.2&"))
        self.assertNotIn("+", s.requests[-1][1])
        self.assertEqual([[r["id"] for r in page["records"]], page["reportedTotal"], page["hasMore"]],
                         [["9912345678", "9912345679"], 12345, True])
        self.assertIn("by title, not by best match", page["warnings"][0])
        self.confirmed(s, " 9912345679 ", "The marsh: a tidal survey")
        self.assertEqual([s.params()[k] for k in ("startRecord", "maximumRecords", "query")],
                         ["1", "2", inside + "alma.mms_id==9912345679"])
        self.confirmed(s, "https://search.example.edu/fulldisplay?docid=alma9912345678&vid=01X&lang=en")
        for rid in ("12345678", "991234", "9912345678 or 1", "https://other.example.edu/fulldisplay?vid=01X&docid=alma9912345678"):
            self.assertIn("MMS ID", s.record(rid))
        self.assertEqual(len(s.requests), 3)

    def test_library_catalog_authors_and_dates(self):
        def record(old="", new="", **changes):
            return self.confirmed(Source("alma", books(book(**changes).replace(old, new))), "9912345678")
        self.assertEqual(record("<role><roleTerm>author.</roleTerm></role>")["authors"], ["Rivera, Ana"])
        self.assertEqual(record("thesis advisor.", "Author,")["authors"], ["Lee, B.", "Rivera, Ana"])
        self.assertEqual(record("<role><roleTerm>thesis advisor.</roleTerm></role>")["authors"], ["Rivera, Ana"])
        self.assertEqual(record("author.", "aut")["authors"], ["Rivera, Ana"])
        self.assertEqual(record("author.", "thesis advisor.")["authors"], [])  # The main name of a catalog entry can be another role.
        for dates, year in (("<dateIssued>19uu</dateIssued><dateIssued>[1998?]</dateIssued>", "1998"), ("", None),
                            ("<dateOther>2015.</dateOther><dateCreated>2014</dateCreated>", "2014"),
                            ("<dateCreated>2014</dateCreated><dateIssued>2015</dateIssued>", "2015")):
            self.assertEqual(record(dates=dates)["date"], year)

    def test_library_catalog_refuses_other_records_and_broken_answers(self):
        unknown = "<diagnostics><diagnostic xmlns=\"http://www.loc.gov/zing/srw/diagnostic/\">Unsupported index</diagnostic></diagnostics>"
        empty = "<record><recordData/><recordIdentifier>9912345678</recordIdentifier></record>"
        for reply, message in ((books(), "could not be confirmed"), (books(book(), book()), "could not be confirmed"),
                               (books(book(9912345679)), "could not be verified"), (books(empty), "could not be verified"),
                               (books(book(), more=unknown), "could not be verified")):
            s = Source("alma", reply, books(book()))
            self.refused(s, "9912345678", message)
            self.confirmed(s, "9912345678")  # One odd answer does not stop the source.
        for reply in (books(more=unknown), books(total=""), books(total=3), books(empty), books(book(title=""))):
            self.assertIn("could not be verified", Source("alma", reply).search())  # Not an empty result.
        for odd in (book("5"), book().replace("<titleInfo><title>Tidal marsh survey</title></titleInfo>", ""),
                    book().replace("<recordIdentifier>9912345678</recordIdentifier>", "")):
            page = Source("alma", books(odd, book())).search()  # One odd record does not hide the others.
            self.assertEqual([page["count"], page["omittedCount"]], [1, 1])
        self.assertEqual(Source("alma", books()).search()["count"], 0)
        self.assertEqual(Source("alma", books(total=5)).search(page=2)["count"], 0)  # Past the last page.
        self.assertIn("could not be verified", Source("alma", books(total=6)).search(page=2))  # Page 2 should hold the sixth.
        for c in "\x00 \x08 \x0b \x0c \x0e \x1f \ufffe \uffff &#0; &#12; &#x1F; &#xffff; &#55357; &#x110000;".split(" "):  # XML forbids them all.
            pasted = Source("alma", books(book()).replace("Notes", "Field" + c + "notes, Zo&#235; &#x1F989;"))
            self.assertEqual(pasted.search()["records"][0]["summary"], "Field notes, Zoë \U0001f989", ascii(c))
        # An answer must not declare entities, also not behind a character that is taken out before the reading.
        declared = [books(book()).replace("?>", '?><!%s x [<!ENTITY a "b">]>' % word) for word in ("DOCTYPE", "DOC\x00TYPE", "DOC&#0;TYPE")]
        for reply in ("<html><p>Are you human?</html>", "<html><title>Sign in</title></html>", *declared, "{}", "",
                      (401, {}, ""), (404, {}, ""), (410, {}, "")):  # Here a 401 or a 404 closes the search as a whole.
            for ask in (Source.search, lambda source: source.record("9912345678")):
                s = Source("alma", reply)
                self.assertIn("not available right now", ask(s), reply)
                self.assertIn("temporarily limited", ask(s))
        self.assertIn("exceeds the safe size", Source("alma", books(book(), more=" " * 4000000)).search())

    def test_only_a_library_catalog_is_asked_for_xml(self):
        for site, accept in (("alma", "application/xml, text/xml"), ("dspace", "application/json")):
            s, seen = Source(site, *RECORDS[site][:1]), []
            with mock.patch.object(s, "fetch", lambda *request, fetch=s.fetch: seen.append(request[4]) or fetch(*request)):
                s.search()
            self.assertEqual(seen, [{"Accept": accept, "User-Agent": core.USER_AGENT}])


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

    def test_a_site_that_asks_for_a_pause_gets_no_two_requests_at_once(self):
        now = core.now_ms()
        for site, own, expected in (("dspace", {}, [2.2]), ("alma", {"interval": 10000}, [10, 20])):
            s, waits = Source(site, *RECORDS[site][:1] * 3), []
            s.options = finders.options(dict(SITES[site], id="campus", school="x", repository="y", **own))

            async def sleep(seconds):
                waits.append(seconds)
            with mock.patch.object(core, "sleep", sleep), mock.patch.object(core, "now_ms", lambda: now):
                self.assertEqual([s.search()["count"] for _ in range(3)], [1, 1, 1])
            self.assertEqual(waits, expected)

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
        servers = [Source("escholarship", *replies, turns=os.path.join(folder.name, "shared.sqlite"))
                   for replies in ([empty], [empty], [], [(403, {}, "")], [])]
        now, waits = core.now_ms(), []

        async def sleep(seconds):
            waits.append(seconds)
        for wait, server, answer in ((0, 0, "count"), (1000, 1, "count"), (60000, 2, "temporarily limited"),
                                     (62000, 3, "not available right now"), (3600000, 4, "temporarily limited")):
            with mock.patch.object(core, "now_ms", lambda: now + wait), mock.patch.object(core, "sleep", sleep):
                self.assertIn(answer, servers[server].search())
        self.assertEqual([len(s.requests) for s in servers], [1, 1, 0, 1, 0])
        self.assertEqual(waits, [3.5])  # The second request leaves four and a half seconds after the first.
        with mock.patch.object(finders, "TURNS", os.path.join(folder.name, "clock.sqlite")):
            with mock.patch.object(core, "now_ms", lambda: now + 3600000):
                self.assertEqual(finders.take_turn("example.edu", 4000), 0)
            with mock.patch.object(core, "now_ms", lambda: now):  # The clock was set back by an hour.
                self.assertEqual(finders.take_turn("example.edu", 4000), 4000)
        s = Source("escholarship", turns="/dev/null/turns.sqlite")  # Without a count, nothing is sent.
        self.assertIn("temporarily limited", s.search())
        s = Source("dspace", dspace(), (403, {}, ""), turns="/dev/null/turns.sqlite")  # Other hosts do not count together.
        self.assertEqual(s.search()["count"], 0)
        self.assertIn("not available right now", s.search())
        self.assertIn("temporarily limited", s.search())  # And this server still remembers the refusal.

    def test_a_refusal_during_a_wait_counts(self):
        empty = {"data": {"unit": {"items": {"total": 0, "nodes": []}}}}
        for site, own, reply in (("escholarship", {}, empty), ("dspace", {"interval": 10000}, dspace())):
            s, waits = Source(site, reply), []
            s.options = finders.options(dict(SITES[site], id="campus", school="x", repository="y", **own))
            host = urllib.parse.urlsplit(s.options["client"].origin).hostname

            async def sleep(seconds):  # Another server is refused while this one waits for its turn.
                waits.append(seconds)
                finders.take_turn(host, rest_until=core.now_ms() + finders.HOUR)
            with mock.patch.object(core, "sleep", sleep):
                self.assertEqual(s.search()["count"], 0)
                self.assertIn("temporarily limited", s.search())
            self.assertEqual([len(s.requests), len(waits)], [1, 1], site)

    def test_two_used_turns_are_not_a_rest(self):
        now = core.now_ms()
        with (mock.patch.object(finders, "TURNS", os.path.join(folder.name, "two.sqlite")),
              mock.patch.object(core, "now_ms", lambda: now)):
            self.assertFalse(finders.rests("example.edu"))  # No file yet.
            self.assertEqual([finders.take_turn("example.edu", 4000) for _ in range(2)], [0, 4000])
            with self.assertRaises(finders.FinderError):
                finders.take_turn("example.edu", 4000)
            self.assertFalse(finders.rests("example.edu"))
            finders.take_turn("example.edu", 4000, now + finders.HOUR)
            self.assertEqual([finders.rests(host) for host in ("example.edu", "other.example.edu")], [now + finders.HOUR, 0])
            now += finders.HOUR
            self.assertFalse(finders.rests("example.edu"))

    def test_a_turn_is_timed_once_the_file_is_free(self):
        turns, now, reads = os.path.join(folder.name, "locked.sqlite"), core.now_ms(), []

        def clock():
            with contextlib.closing(sqlite3.connect(turns, timeout=0)) as db:
                try:
                    db.execute("BEGIN IMMEDIATE")
                    reads.append("free")
                except sqlite3.OperationalError:
                    reads.append("ours")
            return now + 3000 * (reads[-1] == "ours")  # It took three seconds to get the file.
        with mock.patch.object(finders, "TURNS", turns):
            with mock.patch.object(core, "now_ms", lambda: now):
                finders.take_turn("example.edu", 4000)
            with mock.patch.object(core, "now_ms", clock):
                self.assertEqual(finders.take_turn("example.edu", 4000), 1000)  # Four seconds after the first turn.
        self.assertEqual(reads, ["free", "ours"])

    def test_a_refusal_outlasts_the_server(self):
        turns = os.path.join(folder.name, "again.sqlite")
        first, second, third = (Source("dspace", reply, turns=turns) for reply in ((403, {}, ""), dspace(), dspace()))
        self.assertIn("not available right now", first.search())
        now = core.now_ms()
        self.assertIn("temporarily limited", second.search())  # A new session starts a new server.
        self.assertIn("temporarily limited", second.record(UUID))
        self.assertEqual(second.requests, [])
        self.assertEqual(Source("dataverse", hits(), turns=turns).search()["count"], 0)  # Another host.
        with mock.patch.object(core, "now_ms", lambda: now + finders.HOUR + 1000):
            self.assertEqual(third.search()["count"], 0)

    def test_a_record_is_kept_for_a_while_unless_a_fresh_one_is_asked_for(self):
        s = Source("dataverse", version(), version())
        self.assertEqual([s.record("10.1234/ABC")["lookup"]["cacheHit"], s.record("doi:10.1234/abc")["lookup"]["cacheHit"],
                          len(s.requests)], [False, True, 1])
        self.assertFalse(s.call("record", id="10.1234/ABC", refresh=True)["lookup"]["cacheHit"])
        self.assertEqual(len(s.requests), 2)

    def test_what_a_client_is_told(self):
        for site, how in (("dspace", "by public keywords"), ("escholarship", "Titles and full text are not searched"),
                          ("figshare", "newest first. An item must have them all. Short and common words")):
            with mock.patch.dict(SITES[site], terms=" Terms apply."):
                options = Source(site).options
            self.assertEqual(options["serverInfo"], {"name": "campus-finder", "version": "0.1.0", "title":
                                                     "Finder for Example Repository (Example University)"})
            search, record = options["tools"]
            self.assertEqual([search["name"], record["name"]], ["campus_search", "campus_record"])
            self.assertIn("Example Repository (Example University) records by ", search["description"])
            self.assertIn(how, search["description"])
            self.assertIn(finders.KINDS[site].help, record["description"])
            for tool in (search, record):
                self.assertTrue(tool["description"].endswith(" Terms apply."))

    def test_the_command_line(self):
        every = [dict(SITES["dspace"], key="001", school="A", repository="X"),
                 dict(SITES["dspace"], key="002", school="B", repository="Y", hold="owner's hold"),
                 {"key": "003", "school": "C", "repository": "Z", "blocked": "ask first"},
                 dict(SITES["dspace"], key="004", school="D", repository="Z", blocked="ask them")]

        def run(*argv):
            with (mock.patch.object(finders, "campuses", lambda: every), mock.patch.object(core, "serve") as serve,
                  mock.patch.object(sys, "argv", ["finders.py", *argv]), contextlib.redirect_stdout(io.StringIO()) as out):
                finders.main()
            return serve.called, out.getvalue()
        self.assertEqual(run(), (False, "001  A: X\n002  B: Y (on hold)\n003  C: Z (no Finder)\n004  D: Z (no Finder)\n"))
        for argv, message in ((["003"], "ask first"), (["004"], "ask them"), (["009"], "Usage: "), (["001", "002"], "Usage: ")):
            with self.assertRaisesRegex(SystemExit, message):
                run(*argv)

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
        wrong = Source("figshare").search("tidal", language="de")
        self.assertTrue(wrong.startswith("Choose language from en, "), wrong)

    def test_the_shared_messages_come_in_the_language_asked_for(self):
        wrong = Source("figshare").call("record", id="x", language="fr")
        self.assertTrue(wrong.startswith("Recherche"), wrong)
        self.assertTrue(wrong.endswith(finders.Figshare.help), wrong)  # What a tool says of its own repository is English.
        page = Source("dspace", dspace(item())).call("search", query="tidal marsh", language="es")
        self.assertEqual([page["count"], page["language"]], [1, "es"])

    def test_nothing_private_or_empty_is_sent(self):
        for site in SITES:
            s = Source(site)
            for query in ("ana@example.edu", "https://example.edu/a", "password: x"):
                self.assertIn("without credentials, email addresses or URLs", s.search(query))
            self.assertIn("Use public keywords, a limit", s.search("%"))
            self.assertEqual(s.requests, [])

    def test_bad_identifiers_are_never_looked_up(self):
        for site in SITES:
            for rid in ("../../x", "10.1234/a/../x", '10.1234/a" OR dsPersistentId:"x', "x" * 40, "https://evil.example/items/" + UUID, "1234/5?x=1", "a b",
                        '1234/5" OR handle:"1234/6', *(known[2] + "?x=1" for known in RECORDS.values())):
                s = Source(site)
                self.assertIsInstance(s.record(rid), str, (site, rid))
                self.assertEqual(s.requests, [], (site, rid))


class Acceptance(unittest.TestCase):
    """The live runner against scripted replies and a clock that only moves when it sleeps."""
    campus = dict(SITES["dataverse"], key="000", id="campus", school="Example University", repository="Example",
                  samples=[{"query": "tidal marsh", "id": "10.1234/aBc", "title": "Tidal Marsh Survey"}])
    page = (200, {"content-type": "text/html"}, "<title>Tidal marsh survey - Example</title>")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for where, name, value in ((live_check, "RECEIPTS", folder.name), (live_check, "commit", lambda: "test"),
                                   (finders, "TURNS", os.path.join(folder.name, "turns.sqlite")),
                                   (core, "now_ms", lambda: int(1000 * self.clock))):
            patch = mock.patch.object(where, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.clock, self.requests, self.replies, self.saved = 1800000000.0, [], [], []

    def fetch(self, url, deadline, method="GET", body=None, headers=None):
        self.requests.append((self.clock, url, headers))
        self.saved.append(live_check.runs("000")[-1])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        status, headers, text, *error = reply if isinstance(reply, tuple) else (
            200, {"content-type": "application/json"}, json.dumps(reply))

        def chunks():
            yield text.encode()
            if error:
                raise error[0]
        return core.Response(status, headers, chunks())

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
        run = self.run_check(*self.good(), samples=self.campus["samples"] * 2)  # No need for the second one here.
        self.assertEqual(run["checks"], dict.fromkeys(live_check.CHECKS, True), run.get("stopped"))
        self.assertTrue(run["qualified"])
        self.assertEqual([run[k] for k in ("campus", "school", "repository", "finder", "reported_total", "finished_utc")],
                         ["000", "Example University", "Example", "campus", 2, live_check.utc(self.clock)])
        self.assertEqual(len(run["requests"]), 4)
        times = [t for t, _, _ in self.requests]
        self.assertTrue(all(b - a >= 2.2 for a, b in zip(times, times[1:])))
        self.assertIn("&per_page=10&start=0", self.requests[0][1])
        self.assertIn("&per_page=1&start=1", self.requests[2][1])
        self.assertEqual({h["User-Agent"] for _, _, h in self.requests}, {run["user_agent"]})  # The Finder's own name.
        self.assertEqual(run["pages"], [  # What each page held, for a later look by someone else.
            {"query": "tidal marsh", "limit": 10, "page": 1, "total": 2, "omitted": 0, "ids": ["10.1234/ABC", "10.1234/DEF"]},
            {"query": "tidal marsh", "limit": 1, "page": 2, "total": 2, "omitted": 0, "ids": ["10.1234/DEF"]}])
        # Every request is on file before it leaves, so a run that is cut off still counts.
        self.assertEqual([(len(r["requests"]), r["qualified"], r["stopped"]) for r in self.saved],
                         [(n, False, "cut off before the end") for n in (1, 2, 3, 4)])

    def test_the_protocol_checks_can_fail(self):
        real = finders.options

        def another(campus):
            options = real(campus)
            options["serverInfo"]["name"] = "another-finder"
            options["tools"][1]["annotations"]["readOnlyHint"] = False
            return options
        with mock.patch.object(finders, "options", another):
            run = self.run_check(*self.good())
        self.assertEqual([c for c in live_check.CHECKS if not run["checks"][c]], ["handshake", "read_only"])
        self.assertFalse(run["qualified"])

    def test_anything_less_is_no_pass(self):
        search, lookup, second, page = self.good()
        kind = {"content-type": "text/html"}
        other = (200, kind, "<title>Another dataset</title><h2>Tidal marsh survey</h2><p>Tidal marsh survey</p>")
        longer = (200, kind, "<title>Intertidal marsh survey</title><h1>Tidal marsh surveys</h1>")
        here = "https://data.example.edu/dataset.xhtml?persistentId=doi%3A10.1234%2FABC"
        for name, replies, missing in (
                ("other record", (hits(hit("10.1234/DEF")),), "known_record_found"),
                ("other title", (hits(hit(name="Renamed \ud835")),), "known_record_found"),  # Half a character.
                ("longer title", (hits(hit(name="Tidal marsh survey, part 2")),), "known_record_found"),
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
                ("landing page refused", (search, lookup, second, (400, kind, page[2])), "public_landing_title_match"),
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
            rest = live_check.seconds_of(run["requests"][-1].get("rest_until", "2000-01-01T00:00:00Z")) - self.clock
            self.assertEqual(rest > 3590, "landing" in name and "any more" not in name, name)  # It may be a check for robots.
            self.clock += 7200

    def test_a_lookup_must_return_the_id_that_the_search_found(self):
        async def other(source, ask, rid):
            return {"id": "10.1234/DEF", "title": "Tidal marsh survey", "url": "https://data.example.edu/dataset/2"}
        with mock.patch.object(finders.Dataverse, "record", other):
            run = self.run_check(self.good()[0], *self.good()[2:])
        self.assertEqual([run["checks"]["search_and_lookup_match"], run["qualified"]], [False, False])

    def test_titles_count_only_where_a_page_names_its_record(self):
        title = "Tidal marsh survey"
        for page in ("<TITLE>\n" + title + " | Example</TITLE>", "<h1 class='x'>Tidal <i>marsh</i>\nsurvey</h1>",
                     '<meta name="citation_title" content="' + title + '">', '<meta name="DC.title" content="%s"/>' % title,
                     "<META content='" + title + "'\nproperty=og:title>"):
            self.assertEqual([t[:18] for t in live_check.page_titles(page)], [title.lower()], page)
        for page in ('<meta name="description" content="%s">' % title, "<h2>%s</h2>" % title, '<meta name="citation_title">'):
            self.assertEqual(live_check.page_titles(page), [], page)

    def test_a_page_that_needs_a_person_is_not_opened(self):
        run = self.run_check(*self.good()[:3], landing_needs_a_person="a human check")
        self.assertEqual([len(run["requests"]), run["qualified"]], [3, False])
        self.assertIn("a human check", run["stopped"])

    def test_page_2_is_never_the_first_request_again(self):
        def page(rows, total=13):
            return {"data": {"unit": {"items": {"total": total, "nodes": rows}}}}
        rows, one = [paper("ab12cd%d" % n) for n in range(30, 43)], {"data": {"item": paper("ab12cd30")}}
        campus = dict(SITES["escholarship"], interval=61000, landing_needs_a_person="a human check", samples=[
            {"query": query, "id": "ab12cd30", "title": "Tidal marsh survey"} for query in ("tidal", "marsh")])
        run = self.run_check(page(rows[:10]), one, page(rows), **campus)
        self.assertEqual([c for c in live_check.CHECKS if not run["checks"][c]], ["public_landing_title_match"], run)
        self.assertEqual([p["ids"] for p in run["pages"]], [["ab12cd%d" % n for n in part] for part in (range(30, 40), range(40, 43))])
        self.assertEqual(len({r["url"] for r in run["requests"]}), 3)
        for before, after in ((rows[:10], rows[:10]), (rows[:10], rows[:12]), (rows[:10], rows[:10] + rows[:3]), (rows[:9], rows)):
            self.clock += 7200  # No second page, a short one, the first one again, or a gap between the two.
            run = self.run_check(page(before), one, page(after), **campus)
            self.assertFalse(run["checks"]["pagination_pass"], run["pages"])
        self.clock += 7200  # Ten hits have no second page of ten, so the next search has to bring more.
        run = self.run_check(page(rows[:10], 10), one, page(rows[:10]), page(rows), **campus)
        self.assertEqual([run["checks"]["pagination_pass"], run["paging_query"], len(run["requests"])], [True, "marsh", 4])
        self.clock += 7200
        run = self.run_check(page(rows[:10], 10), one, page(rows[:9], 9), **campus)
        self.assertEqual([run["checks"]["pagination_pass"], "too few" in run["pagination_note"]], [False, True])

    def test_a_run_starts_only_if_its_second_search_fits(self):
        campus = dict(SITES["escholarship"], interval=61000, landing_needs_a_person="a human check")
        live_check.save("001", [{"requests": [
            {"utc": live_check.utc(self.clock - n), "host": "escholarship.org"} for n in (600, 1200)]}])
        with self.assertRaisesRegex(live_check.Later, "5 requests an hour to escholarship.org"):
            self.run_check(**campus)
        self.assertEqual(self.requests, [])

    def test_a_source_without_a_total(self):
        rows = [article(), article(2222222, site="https://other.example.edu"), *(article(3333330 + n) for n in range(6))]
        run = self.run_check(rows, article(), rows[5:], landing_needs_a_person="a human check", **dict(SITES["figshare"], samples=[
            {"query": "tidal", "id": "7654321", "title": "Tidal marsh survey"}]))
        self.assertTrue(run["checks"]["pagination_pass"], run)
        self.assertEqual([(p["total"], p["omitted"], len(p["ids"])) for p in run["pages"]], [(None, 1, 7), (None, 0, 3)])

    def test_one_hit_is_followed_by_a_broader_search_for_page_2(self):
        search, lookup, second, page = self.good()
        both = [self.campus["samples"][0], {"query": "survey", "id": "10.1234/DEF", "title": "Another survey"}]
        run = self.run_check(hits(hit()), lookup, search, second, page, samples=both)
        self.assertEqual([run["qualified"], run["paging_query"], len(run["requests"])], [True, "survey", 5])
        self.assertIn("q=survey&", self.requests[2][1])
        self.assertIn("q=survey&", self.requests[3][1])
        self.clock += 7200
        run = self.run_check(hits(hit()), lookup, hits(hit()), page, samples=both)
        self.assertEqual([run["checks"]["pagination_pass"], run["qualified"], "too few" in run["pagination_note"]],
                         [False, False, True])
        # Two requests of the last hour are already used, so the broader search does not fit any more.
        run["requests"][:] = run["requests"][:1]
        self.clock += 7200
        run["requests"][0]["utc"] = live_check.utc(self.clock)
        live_check.save("000", [run])
        run = self.run_check(hits(hit()), lookup, samples=both)
        self.assertEqual([len(run["requests"]), run["qualified"]], [2, False])
        self.assertIn("no room under 5 requests an hour", run["stopped"])

    def test_one_redirect_inside_the_site_is_followed(self):
        *replies, page = self.good()
        run = self.run_check(*replies, (302, {"location": "/dataset/1?ip=198.51.100.23"}, ""), page)
        self.assertTrue(run["qualified"])
        self.assertIn("?ip=198.51.100.23", self.requests[-1][1])
        self.assertNotIn("198.51.100.23", json.dumps(run))  # A receipt is public.
        self.clock += 7200
        twice = [(302, {"location": "/dataset/%d" % n}, "") for n in (1, 2)]
        self.assertIn("answered HTTP 302", self.run_check(*replies, *twice)["stopped"])

    def test_requests_that_fail_are_counted(self):
        for error, saved in ((TimeoutError(), "TimeoutError:"), (urllib.error.URLError(OSError("Tunnel connection failed: 502 Bad Gateway")),
                                                                 "URLError: Tunnel connection failed: 502 Bad Gateway")):
            self.clock += 7200
            with mock.patch.object(self, "fetch", side_effect=error):
                run = self.run_check()
            self.assertEqual([len(run["requests"]), run["requests"][0]["error"], run["qualified"]], [1, saved, False])
            self.assertIn("search: " + saved.rstrip(":") + ". Could not connect", run["stopped"])
            self.clock += 7200
            answers = [core.Response(200, {"content-type": "application/json"}, [json.dumps(r).encode()]) for r in self.good()[:3]]
            with mock.patch.object(self, "fetch", side_effect=answers + [error]):  # Only the public page is out of reach.
                run = self.run_check()
            self.assertEqual([len(run["requests"]), run["stopped"], run["qualified"]], [4, saved, False])

        self.assertEqual(live_check.reason(ValueError("\x1b[2K" + "x" * 500)), "ValueError: [2K" + "x" * 185)

    def test_a_refusal_rests_the_host(self):
        self.clock += 0.9  # Receipts keep whole seconds, and a rest must not end early for that.
        run = self.run_check((429, {"retry-after": "7200", "server": "example", "set-cookie": "x"}, ""))
        self.assertEqual([len(run["requests"]), run["qualified"]], [1, False])
        self.assertGreaterEqual(live_check.seconds_of(run["requests"][0]["rest_until"]) - self.clock, 7200)
        self.assertEqual([run["requests"][0][k] for k in ("status", "headers")],
                         [429, {"retry-after": "7200", "server": "example"}])  # Who refused, without cookies.
        self.clock += 7000
        with self.assertRaisesRegex(live_check.Resting, "data.example.edu is resting until"):
            self.run_check()
        self.clock += 300
        self.assertTrue(self.run_check(*self.good())["qualified"])
        for reply in ((403, {}, ""), (401, {}, ""), (405, {}, ""), (302, {}, ""), (200, {}, "<title>Are you human?</title>"),
                      (429, {"retry-after": "9" * 18}, "")):
            for n, before in enumerate(((), self.good()[:1])):  # In answer to a search, and to a lookup.
                self.clock += 7200
                last = self.run_check(*before, reply, origin="https://data%d.example.edu" % n)["requests"][-1]
                self.assertGreater(live_check.seconds_of(last["rest_until"]) - self.clock, 3590, reply)
        with self.assertRaises(live_check.Resting):  # The newest of all the rests on file counts.
            self.run_check(origin="https://data0.example.edu")
        with self.assertRaises(finders.FinderError):  # Every Finder on this computer knows it too.
            finders.take_turn("data0.example.edu")

    def test_a_sixth_request_is_never_sent(self):
        self.run_check(hits(hit("10.1234/DEF")))
        run = self.run_check(*self.good()[:3], (302, {"location": "/dataset/1"}, ""), self.page)
        self.assertEqual([len(self.requests), run["qualified"]], [5, False])

    def test_hourly_limits_hold_across_runs(self):
        self.run_check(*self.good())
        with self.assertRaisesRegex(live_check.Later, "5 requests an hour to data.example.edu until"):
            self.run_check()
        for n in range(4):
            self.run_check(*self.good(), origin="https://data%d.example.edu" % n)
        with self.assertRaisesRegex(live_check.Later, "20 requests an hour") as later:
            self.run_check(origin="https://data9.example.edu")
        times = [t for t, _, _ in self.requests]
        self.assertEqual(len(times), 20)
        self.assertTrue(all(b - a >= 2.2 for a, b in zip(times, times[1:])))  # Also from one campus to the next.
        self.clock = later.exception.until - 2
        with self.assertRaises(live_check.Later):
            self.run_check(origin="https://data9.example.edu")
        self.clock = later.exception.until
        self.assertTrue(self.run_check(*self.good(), origin="https://data9.example.edu")["qualified"])
        self.assertGreater(self.requests[-4][0] - self.requests[3][0], 3600)

    def test_one_runner_remembers_all_its_runs(self):
        network = live_check.Network(lambda: self.clock, self.sleep, self.fetch)
        first, other = self.campus, dict(self.campus, key="001", origin="https://other.example.edu")
        self.replies = [hits(hit()), version("10.1234/XYZ"), hits(hit()), version("10.1234/XYZ")]  # Two requests each.
        for campus in (first, other):
            live_check.check(campus, network)
        with self.assertRaisesRegex(live_check.Later, "5 requests an hour to data.example.edu"):
            live_check.check(first, network)

    def test_a_slow_source_keeps_its_own_pace(self):
        self.run_check(*self.good(), interval=31000)
        times = [t for t, _, _ in self.requests]
        self.assertTrue(all(31 <= b - a < 35 for a, b in zip(times, times[1:])))

    def test_a_library_catalog_is_checked_too(self):
        run = self.run_check(*[(200, {}, books(book()))] * 2, samples=[
            {"query": "tidal", "id": "9912345678", "title": "Tidal marsh survey"}], **SITES["alma"])
        self.assertTrue(run["checks"]["search_and_lookup_match"], run)

    def test_a_turn_is_counted_when_its_request_leaves(self):
        taken = []
        with mock.patch.object(finders, "take_turn", lambda *host: taken.append(self.clock)):
            self.run_check(*self.good(), interval=31000)
        self.assertEqual(taken[1:], [t for t, _, _ in self.requests[:3]])  # The first call only asks whether the host rests.

    def test_a_host_that_rests_for_a_finder_is_not_asked(self):
        self.run_check(*self.good())
        finders.take_turn("data.example.edu", rest_until=core.now_ms() + finders.HOUR)
        end = self.clock + 3600
        code, text = self.main("--wait", "000")  # Its own limits have room again a few seconds before the rest ends.
        self.assertEqual([code, len(self.requests), len(live_check.runs("000")), 0 < end - self.clock < 10], [1, 4, 1, True], text)
        self.assertIn("000  not run: data.example.edu is resting for a Finder on this computer until " + live_check.utc(end), text)
        self.assertIn("PASS", self.main()[1])  # The last real result stays.

    def test_a_rest_without_a_sane_end_is_still_named(self):
        finders.take_turn("data.example.edu", rest_until=core.now_ms() + 10 ** 15)  # A Finder was told to wait that long.
        self.assertIn("000  not run: data.example.edu is resting for a Finder on this computer until", self.main("000")[1])

    def test_used_turns_are_waited_out(self):
        for _ in range(2):
            finders.take_turn("data.example.edu", 4000)
        self.replies = [*self.good()]
        code, text = self.main("000")
        self.assertEqual([code, self.requests], [1, []], text)
        self.assertIn("000  not run: Finders on this computer use both turns of data.example.edu until", text)
        code, text = self.main("--wait", "000")
        self.assertEqual([code, text.count("waiting"), len(self.requests)], [0, 1, 4], text)

    def test_a_run_that_sends_nothing_is_not_saved(self):
        self.run_check(*self.good())
        self.clock += 7200
        with mock.patch.object(finders, "take_turn", side_effect=[None, finders.FinderError("busy")]):  # No turn is free.
            code, text = self.main("000")
        self.assertEqual([code, len(self.requests), len(live_check.runs("000"))], [1, 4, 1], text)
        self.assertRegex(text, r"000  Example University \(Example\): not run\. search: .*temporarily limited")
        self.assertIn("PASS", self.main()[1])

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
        self.assertTrue(3600 < self.requests[4][0] - self.requests[0][0] < 3700)

    def test_nothing_waits_unless_asked(self):
        self.replies, start = [*self.good()], self.clock
        code, text = self.main("000", "001")
        self.assertEqual([code, text.count("PASS"), text.count("001  not run: no room")], [1, 1, 1], text)
        self.assertLess(self.clock - start, 60)

    def test_a_refusal_is_never_waited_out(self):
        self.replies = [(403, {}, "")]
        code, text = self.main("--wait", "000", "001")
        self.assertEqual([code, len(self.requests)], [1, 1], text)
        self.assertRegex(text, r"000  Example University \(Example\): no pass \S+ missing known_record_found, .* \(search: HTTP 403\. ")
        self.assertIn("001  not run: data.example.edu is resting until", text)
        self.assertNotIn("PASS", text)

    def test_the_overview_shows_runs_of_the_current_finder_only(self):
        self.run_check(hits())  # An older run without a pass.
        self.assertNotIn("earlier version", self.main()[1])
        with mock.patch.dict(self.campus, collection="campus"):
            self.assertRegex(self.main()[1], r"no pass \S+ missing .* with an earlier version, so check it again\n")
        self.clock += 7200
        self.run_check(*self.good())
        self.assertIn("000  Example University (Example): PASS", self.main()[1])
        self.assertNotIn("earlier version", self.main()[1])
        campus, code = self.campus, live_check.source
        self.campus = dict(campus, hold="owner's hold")  # Changes nothing that the pass speaks for.
        self.assertRegex(self.main()[1], r"PASS \S+\. On hold: owner's hold\n")
        with mock.patch.dict(self.campus, collection="campus"):  # Nobody should check it again while the hold stands.
            self.assertRegex(self.main()[1], r"PASS \S+ with an earlier version\. On hold: owner's hold\n")
        for change in (mock.patch.dict(campus, collection="campus"), mock.patch.object(core, "USER_AGENT", "another name"),
                       mock.patch.dict(finders.KINDS, dataverse=finders.DSpace), mock.patch.object(live_check, "RULES", 0),
                       mock.patch.object(live_check, "source", lambda part: code(part).replace("def words(", "def terms(")),
                       mock.patch.object(live_check, "source", lambda part: code(part).replace("def serve(", "def run("))):
            self.campus = campus
            with change:
                self.assertIn("with an earlier version, so check it again", self.main()[1])
        self.campus = campus
        with mock.patch.object(live_check, "source", lambda part: code(part).replace("class DSpace", "class Other")):
            self.assertNotIn("earlier version", self.main()[1])  # Another repository's adapter.
        self.campus = dict(self.campus, id="other_finder", hold="owner's hold")
        self.assertIn("000  Example University (Example): not run. owner's hold", self.main()[1])

    def test_only_one_runner_at_a_time(self):
        def busy(campus, network):  # Start a second one while the first is at work.
            with (mock.patch.object(live_check, "check", side_effect=AssertionError("two at once")),
                  self.assertRaisesRegex(SystemExit, "Another live check")):
                live_check.main()
            raise live_check.Later("no room", 0)
        with mock.patch.object(live_check, "check", busy):
            self.assertIn("no room", self.main("000")[1])

    def test_a_hold_added_during_a_wait_counts(self):
        states = [[self.campus], [self.campus], [dict(self.campus, hold="owner's hold")]]
        with (mock.patch.object(finders, "campuses", lambda: states.pop(0)), mock.patch.object(live_check.time, "sleep"),
              mock.patch.object(live_check, "check", side_effect=live_check.Later("no room", 0)),
              mock.patch.object(sys, "argv", ["x", "--wait", "000"]), contextlib.redirect_stdout(io.StringIO()) as out):
            self.assertEqual(live_check.main(), 1)
        self.assertIn("skipped: owner's hold", out.getvalue())

    def test_held_campuses_are_skipped(self):
        held, none = dict(self.campus, hold="owner's hold"), {"key": "001", "school": "No Finder", "blocked": "ask first"}
        with (mock.patch.object(finders, "campuses", lambda: [held, none]), contextlib.redirect_stdout(io.StringIO()) as out,
              mock.patch.object(sys, "argv", ["x", "000", "001"])):
            self.assertEqual(live_check.main(), 1)
        self.assertEqual("000  skipped: owner's hold\n001  skipped: ask first\n", out.getvalue())
        self.assertEqual(live_check.runs("000"), [])
        self.campus = dict(self.campus, blocked="ask first")
        self.assertIn("not run. ask first", self.main()[1])  # The overview tells the reason too.
        self.assertEqual([self.main("000")[1], self.requests], ["000  skipped: ask first\n", []])

    def test_an_unknown_key_stops_before_the_first_request(self):
        with contextlib.redirect_stderr(io.StringIO()) as out, self.assertRaises(SystemExit):
            self.main("000", "13")
        self.assertIn("unknown campus 13. ", out.getvalue())
        self.assertEqual(self.requests, [])

    def test_robots_txt_is_read_first_and_kept(self):
        def robots(text, status=200, kind="text/plain"):
            return status, {"content-type": kind, "content-length": str(len(text))}, text
        for text in ("User-agent: *\nDisallow: /search\n", "", "User-agent: other\nDisallow: /\n"):
            with self.subTest(text):
                self.setUp()
                self.replies = [robots(text), *self.good()]
                code, out = self.main("--robots", "000")
                self.assertEqual((code, len(self.requests)), (0, 5), out)
                self.assertTrue(self.requests[0][1].endswith("/robots.txt"))
                self.assertEqual([r["finder"] for r in live_check.runs("000")], [None, "campus"])
        self.setUp()
        self.replies = [(*robots("gone" * 200000, 404), ConnectionResetError("closed")), *self.good()]  # No file, no rules.
        self.assertEqual(self.main("--robots", "000")[0], 0)
        for reply, why in ((robots("User-agent: *\nDisallow: /api\n"), "robots.txt closes"),
                           (robots("User-agent: *\nDisallow: /*/search\n"), "robots.txt closes"),
                           (robots("User-agent: *\nDisallow: /\n"), "robots.txt closes"),
                           (robots("<html>Are you a robot?</html>", 200, "text/html"), "could not be read: HTTP 200, text/html"),
                           (robots("no", 403), "could not be read: HTTP 403"), (robots("", 202), "could not be read: HTTP 202")):
            with self.subTest(reply):
                self.setUp()
                self.replies = [reply]
                code, out = self.main("--robots", "000")
                self.assertEqual((code, len(self.requests)), (1, 1), out)  # Nothing but robots.txt was asked for.
                self.assertIn(why, out)
                self.assertEqual("rest_until" in live_check.runs("000")[0]["requests"][0], "could not be read" in why)

    def test_robots_txt_is_asked_for_once_in_a_run(self):
        for status in (200, 404):  # The second campus is on the same host, so it has to wait for an hour.
            with self.subTest(status):
                self.setUp()
                self.replies = [(status, {"content-type": "text/plain"}, ""), *self.good(), *self.good()]
                code, out = self.main("--robots", "--wait", "000", "001")
                self.assertEqual([code, out.count("PASS"), out.count("waiting: no room")], [0, 2, 1], out)
                self.assertEqual([url.endswith("/robots.txt") for _, url, _ in self.requests], [True] + [False] * 8)
        page = "<p>Are you a robot?</p>"
        cut = {"content-length": "94"}  # The last four answers break off. Python reports no error if the length was announced.
        for reply in (ConnectionResetError("closed"), (500, {}, ""), (200, {}, page), (200, {}, page * 25000), (200, {}, "#" * 512001),
                      (200, {}, page, ConnectionResetError("closed")), (200, {}, "", ConnectionResetError("closed")),
                      (200, cut, "User-agent: *\nDisallow:"), (200, cut, "")):
            with self.subTest(str(reply)[:40]):
                self.setUp()
                self.replies = [reply] * 2
                code, out = self.main("--robots", "--wait", "000", "001")
                self.assertEqual([code, len(self.requests), out.count("robots.txt could not be read")], [1, 1, 2], out)
                self.assertEqual(finders.rests("data.example.edu") > 0, isinstance(reply, tuple), out)  # Any answer rests the site.

    def test_robots_txt_is_asked_for_only_if_the_check_can_follow(self):
        self.run_check(*self.good())
        code, out = self.main("--robots", "000")  # Four of five requests an hour are gone.
        self.assertEqual([code, len(self.requests), out.count("not run: no room under 5 requests an hour")], [1, 4, 1], out)
        self.setUp()
        finders.take_turn("data.example.edu", rest_until=core.now_ms() + 3600000)  # It refused a Finder on this computer.
        code, out = self.main("--robots", "--wait", "000")
        self.assertEqual([code, self.requests, out.count("resting for a Finder")], [1, [], 1], out)

    def test_robots_txt_is_not_asked_for_on_a_shared_host(self):
        self.campus = dict(self.campus, interval=61000, landing_needs_a_person="a human check", **SITES["escholarship"])
        code, out = self.main("--robots", "--wait", "000", "001")
        self.assertEqual([code, self.requests, out.count("not run: leave out --robots here")], [1, [], 2], out)

    def test_a_longer_pause_in_robots_txt_is_kept(self):
        def asks(text):
            return 200, {"content-type": "text/plain"}, "User-agent: *\nCrawl-delay: " + text + "\n"
        put = ' between two requests. Set "interval" in campuses.json to %d first'
        for text, why in (("10", "10 seconds" + put % 10000), ("2.5 # please", "2.5 seconds" + put % 2500), ("1", "1 second" + put % 2200),
                          ("10s", "a pause that this program cannot read"), ("ten", "a pause that this program cannot read")):
            with self.subTest(text):
                self.setUp()
                self.replies = [asks(text)]
                code, out = self.main("--robots", "000", "001")
                self.assertEqual([code, len(self.requests), out.count("robots.txt asks for " + why)], [1, 1, 2], out)
        self.assertNotIn("robots.txt asks", self.main()[1])  # Nothing was checked, so the overview has no result.
        self.setUp()
        self.campus, self.replies = dict(self.campus, interval=10000), [asks("10.0"), *self.good()]
        self.assertEqual(self.main("--robots", "000")[0], 0)
        times = [t for t, _, _ in self.requests]
        self.assertTrue(all(b - a >= 10 for a, b in zip(times, times[1:])), times)
        self.setUp()
        self.replies = [(200, {}, "User-agent: *\nCrawl-delay: 20\nDisallow: /\n")]
        self.assertIn("robots.txt closes", self.main("--robots", "000")[1])  # That counts more than the pause.

    def test_robots_txt_is_read_like_the_standard_says(self):
        def rules(*lines):
            return live_check.Rules("\r\n".join(lines))
        api = "https://data.example.edu/api/search?q=tidal%20marsh"
        everyone = "User-agent: *"
        for closed, lines in (
                (False, []), (False, ["# nothing"]), (False, [everyone, "Disallow:"]), (True, [everyone, "Disallow: /"]),
                (True, ["\ufeff" + everyone, "Disallow: /"]), (True, ["user-agent:*", "DISALLOW : /api # no programs"]),
                (True, [everyone, "Allow: /", "Disallow: /api/"]),  # The longest line decides, wherever it stands.
                (False, [everyone, "Disallow: /", "Allow: /api/"]), (False, [everyone, "Disallow: /api", "Allow: /api"]),
                (True, [everyone, "Disallow: /admin", "", "Disallow: /api/"]),  # An empty line ends nothing.
                (True, [everyone, "Allow: /", "User-agent: other", "Allow: /", everyone, "Disallow: /api/"]),
                (True, ["User-agent: other", everyone, "Disallow: /api/"]), (False, ["User-agent: other", "Disallow: /"]),
                (True, ["User-agent: Research-Metadata-Check/1.0", "Disallow: /", everyone, "Allow: /"]),
                (False, ["User-agent: research-metadata-check", "Disallow: /admin", everyone, "Disallow: /"]),
                (True, [everyone, "Sitemap: https://data.example.edu/map.xml", "User-agent: other", "Disallow: /*/search"]),
                (False, [everyone, "Crawl-delay: 1", "User-agent: other", "Disallow: /"]),
                (True, ["Disallow: /", everyone, "Allow: /admin"]), (True, ["User agent: *", "Disallow: /"]),
                (True, ["Allow: /api", everyone, "Disallow: /"]), (True, [everyone + " and all others", "Disallow: /"]),
                (True, [everyone, "Disallow: /%61pi/"]), (False, [everyone, "Disallow: /%2A"]),  # A star that means itself.
                (True, [everyone, "Disallow: /*?q="]), (True, [everyone, "Disallow: api"]),
                (True, [everyone, "Allow: /api/search", "Disallow: /*?"]), (True, [everyone, "Disallow: /api/", "Allow: /*a*p*i"]),
                (True, [everyone, "Disallow: /api/s", "Allow: /%61pi/"]),
                (False, [everyone, "Disallow: /", "Allow: /api/*"]),
                (True, [everyone, "Disallow: /*tidal marsh$"]), (True, [everyone, "Disallow: /*%20marsh$"]),
                (True, [everyone, "Disallow: /*%"]), (True, [everyone, "Disallow: /%61pi/*%2"]),  # Decoded, the address has no %.
                (False, [everyone, "Disallow: /", "Allow: /%61pi"]), (True, [everyone, "Disallow: /", "Allow: /api%2F"]),
                (True, [everyone, "Disallow: /", "Allow: api"]),
                (False, [everyone, "Disallow: /api/search$"]), (False, [everyone, "Disallow: /*tidal$"]),
                (False, [everyone, "Disallow: " + "/*" * 40 + "!"]), (False, [everyone, "Disallow: /" + "*" * 40 + "!"])):
            with self.subTest(lines):
                self.assertEqual(rules(*lines).closes(api), closed)
        for closed, lines in ((True, ["Disallow: /\u00e9", "Allow: /*api"]), (False, ["Disallow: /", "Allow: /\u00e9"])):
            self.assertEqual(rules(everyone, *lines).closes("https://data.example.edu/%C3%A9/api"), closed, lines)
        for delay, lines in ((0, [everyone, "Crawl-delay:"]), (0, ["User-agent: other", "Crawl-delay: 9"]),
                             (7.5, [everyone, "Crawl-delay: 5", "", "Crawl-delay: 7.5"]), (3, ["Crawl delay: 3", everyone]),
                             (float("inf"), [everyone, "Request-rate: 1/10", "Crawl-delay: 1"])):
            self.assertEqual(rules(*lines).delay, delay, lines)
        for text in ('{"error": "no"}', "\n<html>\nUser-agent: research-metadata-check/1.0\n</html>", "Not found"):
            self.assertFalse(live_check.Rules(text).known, text)
        self.assertTrue(rules("Disallow: /admin").known)  # Some sites leave out the line above it.
        self.replies = [(200, {"content-type": "text/html"}, "User-agent: *\nDisallow: /admin\n"), *self.good()]
        self.assertEqual(self.main("--robots", "000")[0], 0)  # Some sites name the wrong type for a real file.

    def test_a_run_that_is_cut_off_rests_the_host(self):
        self.run_check(*self.good())  # What was on file when the first request left:
        live_check.save("000", [self.saved[0]])
        with self.assertRaisesRegex(live_check.Resting, "data.example.edu is resting until"):
            self.run_check()
        self.assertNotIn("rest_until", self.saved[1]["requests"][0])  # The next one left after a good answer.

    def test_the_page_host_must_be_free_too(self):
        campus = dict(SITES["scoped"], samples=[{"query": "tidal", "id": UUID, "title": "Tidal marsh survey"}])
        rest = {"utc": live_check.utc(self.clock), "host": "ir.example.edu", "status": 403,
                "rest_until": live_check.utc(self.clock + 600)}
        live_check.save("001", [{"requests": [rest]}])
        with self.assertRaisesRegex(live_check.Resting, "ir.example.edu is resting"):
            self.run_check(**campus)
        self.assertEqual(self.requests, [])

    def test_unusable_rows_do_not_spoil_page_2(self):
        search, lookup, second, page = self.good()
        rows = [hit(), hit(type="file"), *(hit("10.1234/%d" % n) for n in range(6)), hit(type="file"), hit("10.1234/9")]
        run = self.run_check(hits(*rows), lookup, hits(*rows[5:]), page)
        self.assertTrue(run["qualified"], run)
        self.assertIn("&per_page=5&start=5", self.requests[2][1])
        for wrong in (rows[:5], rows[9:], rows[6:], rows[5:8] + rows[9:], [],
                      [hit(type="file")] * 4 + rows[9:]):  # The page number is ignored, or rows are missing or unusable.
            self.clock += 7200
            run = self.run_check(hits(*rows), lookup, hits(*wrong), page)
            self.assertFalse(run["checks"]["pagination_pass"], wrong)
        rows = [hit(), *(hit("10.1234/%d" % n) for n in range(6))]
        for skip, right in ((5, True), (4, False), (6, False)):  # Seven hits. Page 2 starts with the sixth, not one too early or late.
            self.clock += 7200
            self.assertEqual(self.run_check(hits(*rows), lookup, hits(*rows[skip:]), page)["qualified"], right, skip)

    def test_a_campus_that_shares_its_search_can_have_short_pages(self):
        rows = [thesis(n, "c9" if n in (3, 8) else "c1") for n in range(1, 14)]  # Two are from another campus.
        samples = [{"query": "tidal", "id": "rutgers-lib:1", "title": "Tidal marsh survey"}]
        for total in (7, 9, 10, 13):
            run = self.run_check(theses(*rows[:min(10, total)], total=total), theses(rows[0]), theses(*rows[5:total], total=total),
                                 landing_needs_a_person="a human check", **dict(SITES["rucore"], samples=samples))
            self.assertTrue(run["checks"]["pagination_pass"], run["pages"])
            self.clock += 7200

    def test_text_from_a_site_cannot_steer_the_terminal(self):
        *replies, page = self.good()
        run = self.run_check(*replies, (302, {"location": "https://x.example/\x1b[2K\r000 PASS\x07"}, ""))
        self.assertIn("the landing page redirects to https://x.example/", run["stopped"])
        self.assertTrue(run["stopped"].isprintable())

    def test_a_broken_page_is_read_quickly(self):
        for part in ("<h1>", "<", "<meta ", "<title"):
            start = time.monotonic()
            live_check.page_titles(part * (400000 // len(part)))
            self.assertLess(time.monotonic() - start, 5, part)


class Campuses(unittest.TestCase):
    campuses = finders.campuses()

    def test_roster(self):
        self.assertEqual(len(self.campuses), 29)
        self.assertLessEqual(set("005 007 024 039 051 055 067 071 080 081 091 093 123 167 183".split()),  # Only the owner lifts a hold.
                             {c["key"] for c in self.campuses if c.get("hold")})
        for field, keys in (("landing_needs_a_person", "013 022 067 089 095 101 108 109 110 133 171"),  # Pages that the check must not open.
                            ("note", "007 022 055 080 081 089 095 101 108 109 110 138"),
                            ("terms", "093 171"),  # Both ask an app to show their terms.
                            ("interval", "007 022 089 095 101 108 109 110"),  # These sites get longer pauses.
                            ("community", "133 183"), ("collection", "093 171"), ("without", "051 171"),  # These keep other records out.
                            ("handles", "024 080"), ("dois", "039 171")):
            self.assertLessEqual(set(keys.split()), {c["key"] for c in self.campuses if c.get(field)}, field)
        for field in ("key", "id", "school"):
            values = [c[field] for c in self.campuses]
            self.assertEqual(len(set(values)), 29, field)
        for c in self.campuses:
            self.assertTrue(c.get("kind") in finders.KINDS or c.get("blocked"), c["key"])
            self.assertTrue(c.get("kind") != "dryad" or c.get("hold"), c["key"])  # Dryad refused this check. Ask it first.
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
                self.assertEqual(len(c["samples"]), 2, c["key"])
                for sample in c["samples"]:
                    self.assertTrue(source.normalize(sample["id"]), sample)
                    self.assertTrue(sample["id"].startswith(tuple(c.get("dois", [""]))), sample)


if __name__ == "__main__":
    unittest.main()
