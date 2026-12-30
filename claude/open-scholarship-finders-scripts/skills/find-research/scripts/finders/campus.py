#!/usr/bin/env python3
"""Search and exact lookup for R1 campuses whose own repository has no verified Finder yet.

    python3 r1-recovery/finders.py 101      # one campus as a read-only MCP stdio server
    python3 r1-recovery/finders.py          # list the campuses

Every adapter asks the repository that holds the records, never an index of it. Each campus has
two tools, <id>_search and <id>_record. A lookup that cannot prove that the record is public
and belongs to the campus fails; it never falls back to a wider search.
"""
import asyncio
import contextlib
import json
import os
import re
import sqlite3
import sys
import unicodedata
import urllib.parse
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts", "finders"))
import finder_core as core  # noqa: E402
from finder_core import (  # noqa: E402
    FinderError, clean, count_of, first, form_encode, get, text_of, trim)

# One client name for these Finders and for their live check, so a pass holds for what users run.
# The shared core's name carries the project's address. To use that name, delete this line and check again.
core.USER_AGENT = "research-metadata-check/1.0"
HOUR, MINUTE = 3600000, 61000  # In milliseconds. The minute has a second to spare.
REFUSALS = (202, 403, 405, 406, 429, 503)  # Web firewalls answer 202 or 405 to a program they want to test.
DOI = r"10\.[0-9]{4,9}/[A-Za-z0-9][A-Za-z0-9._/-]{0,180}"
UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
HANDLE = r"[0-9][0-9.]{0,19}/[A-Za-z0-9._-]{1,60}"


def campuses():
    with open(os.path.join(HERE, "campuses.json"), encoding="utf-8") as file:
        return json.load(file)


# --- Shared helpers -----------------------------------------------------------
def need(condition, code="schema"):
    if not condition:
        raise FinderError(code)


def rows_of(value):
    need(isinstance(value, list))
    return value


def one(value):
    """The first entry of a multi-valued field, or the value itself."""
    return get(value, 0) if isinstance(value, list) else value


def many(value):
    """A field that the source writes as a list only when it has more than one entry."""
    return value if isinstance(value, list) else [] if value is None else [value]


def people(values):
    """Up to 30 names, and how many the source lists."""
    found = values if isinstance(values, list) else []
    return {"authors": [x for x in (clean(v, 160) for v in found[:30]) if x], "authorCount": len(found) or None}


def result(rid, title, url, **fields):
    title = clean(title, 500)
    need(title)
    return dict({"id": rid, "title": title, "url": url}, **fields)


def doi_of(value):
    """A bare DOI from any usual spelling, or None."""
    text = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", trim(value) if isinstance(value, str) else "",
                  count=1, flags=re.I)
    return text if re.fullmatch(DOI, text) and not re.search(r"(?:^|/)\.{0,2}(?:/|$)", text) else None


def plain(text):
    """Lower-case words. Neither an accent that is a character of its own nor a curly apostrophe may cut a word."""
    text = re.sub(r"(?<=\w)[\u2018\u2019](?=\w)", "'", unicodedata.normalize("NFC", text.lower()))
    kept = (c if c.isalnum() or c in "_'." or unicodedata.category(c)[0] == "M" else " " for c in text)
    return " ".join("".join(kept).split())


def words(query):
    """Plain words only. Lucene operators and field names in user text would otherwise change the search or break it."""
    text = plain(query)
    need(re.search(r"\w", text), "invalid")
    return text


def tree(text):
    """An XML answer. One that declares its own entities is refused, because they can grow without limit."""
    need(isinstance(text, str) and "<!DOCTYPE" not in text, "format")
    try:
        # A character that XML forbids, such as a page break pasted into an abstract, must not hide the whole answer.
        return ElementTree.fromstring(re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", text))
    except ElementTree.ParseError:
        raise FinderError("format") from None


def path_part(text):
    return urllib.parse.quote(text, safe="-_.~")


TURNS = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "open-scholarship-finders",
                     "r1-recovery-turns.sqlite")


def take_turn(host, shared=0, rest_until=None):
    """Send nothing to a host that rests. Every campus is its own server, and clients start servers again
    with each session, so one local file tells them all. Some hosts count their campuses together and
    allow two requests a minute: for these the file also keeps the turns, at least "shared" milliseconds
    apart. A rest takes both turns until it ends. Returns the milliseconds to wait before sending."""
    start = now = core.now_ms()
    try:
        os.makedirs(os.path.dirname(TURNS), exist_ok=True)
        with contextlib.closing(sqlite3.connect(TURNS, timeout=5)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS turns(host TEXT, taken INTEGER)")
            db.execute("BEGIN IMMEDIATE")
            start = now = core.now_ms()  # Again, because another server may have held the file for a while.
            db.execute("DELETE FROM turns WHERE taken <= ?", (now - MINUTE,))
            used = [taken for taken, in db.execute("SELECT taken FROM turns WHERE host = ?", (host,))]
            need(rest_until or len(used) < 2, "busy")
            start = max([now] + [min(taken, now) + shared for taken in used])  # The clock may have been set back.
            times = [rest_until - MINUTE] * 2 if rest_until else [start] if shared else []
            db.executemany("INSERT INTO turns VALUES(?, ?)", [(host, t) for t in times])
    except (OSError, sqlite3.Error):
        need(not shared, "busy")  # Without a count, send nothing. Other hosts still rest in this server's memory.
    return start - now


def rests(host):
    """When the rest ends that any server on this computer has recorded, or 0. A rest is one time written twice."""
    try:
        with contextlib.closing(sqlite3.connect(TURNS, timeout=1)) as db:
            twice = db.execute("SELECT taken FROM turns WHERE host = ? GROUP BY taken HAVING count(*) > 1", (host,)).fetchall()
    except sqlite3.Error:
        return 0
    end = max([taken + MINUTE for taken, in twice], default=0)
    return end if end > core.now_ms() else 0


# --- DSpace 7 and later -------------------------------------------------------
# https://github.com/DSpace/RestContract/blob/main/search-endpoint.md
class DSpace:
    help = "An item UUID, item URL or handle from this repository."

    def __init__(self, campus):
        self.api, self.site, self.community = campus["api"], campus["site"], campus.get("community")
        # Set where a site also holds another university's items: its community, or the handles to accept.
        self.without, self.prefix = campus.get("without"), campus.get("handles", "")
        if self.community:
            self.note = "Search can also list items that another member only shares here. Read the record to confirm it."

    def normalize(self, rid):
        text = trim(rid)
        item = re.fullmatch(r"(?:" + re.escape(self.site) + r"/(?:items|entities/[a-z]+)/)?(" + UUID + ")", text, re.I)
        if item:
            return item[1].lower()
        handle = re.fullmatch(r"(?:hdl:|https?://hdl\.handle\.net/|" + re.escape(self.site) + "/handle/)?(" + HANDLE + ")",
                              text, re.I)
        need(handle and not doi_of(text), "invalid")
        return handle[1]

    def parse(self, item):
        rid, handle = get(item, "uuid"), get(item, "handle")
        need(get(item, "type") == "item" and isinstance(rid, str) and re.fullmatch(UUID, rid))
        need(get(item, "inArchive") is True and get(item, "discoverable") is True
             and get(item, "withdrawn") is False, "unavailable")
        need(isinstance(handle, str) and re.fullmatch(HANDLE, handle) and handle.startswith(self.prefix), "unavailable")
        metadata = get(item, "metadata")

        def values(*fields):
            found = next((get(metadata, f) for f in fields if get(metadata, f)), [])
            return [get(v, "value") for v in found] if isinstance(found, list) else []
        dois = [d for d in (doi_of(v) for f in ("dc.identifier.doi", "dc.identifier.uri", "dc.identifier")
                            for v in values(f)) if d]
        return result(rid, first(one(values("dc.title")), get(item, "name")), self.site + "/items/" + rid,
                      handle=handle, permalink="https://hdl.handle.net/" + handle, doi=dois[0] if dois else None,
                      **people(values("dc.contributor.author", "dc.creator")),
                      date=clean(one(values("dc.date.issued", "dc.date.available")), 40) or None,
                      type=clean(one(values("dc.type", "dspace.entity.type")), 80) or None,
                      summary=clean(one(values("dc.description.abstract")), 1400) or None)

    async def find(self, ask, query, size, page, *more):
        pairs = [("dsoType", "item"), ("page", text_of(page)), ("size", text_of(size)), *more]
        if self.community:
            # DSpace ignores a scope it cannot find and searches every member of a shared service
            # (ScopeResolver returns null). Every word must match, so this condition cannot be lost.
            query += ' AND location.comm:"' + self.community + '"'
            pairs.append(("scope", self.community))
        if self.without:
            query += ' AND NOT location.comm:"' + self.without + '"'
        if self.prefix:
            query += " AND handle:" + self.prefix.rstrip("/") + "*"
        data = await ask(self.api + "/discover/search/objects?" + form_encode([("query", query)] + pairs))
        found = get(get(data, "_embedded"), "searchResult")
        total = count_of(get(get(found, "page"), "totalElements"))
        need(total is not None)
        # DSpace leaves out the list when nothing matches.
        rows = rows_of(get(get(found, "_embedded"), "objects")) if total else []
        return total, [get(get(row, "_embedded"), "indexableObject") for row in rows]

    async def search(self, ask, query, limit, page):
        total, items = await self.find(ask, words(query), limit, page - 1)
        return {"rows": items, "parse": self.parse, "total": total}

    async def record(self, ask, rid):
        uuid, item = rid, None
        if "/" in rid:  # The default search hides older versions, which keep their own handles. This one does not.
            _, items = await self.find(ask, 'handle:"' + rid + '"', 2, 0, ("configuration", "default-relationships"))
            need(len(items) == 1, "unavailable")
            uuid, item = self.parse(items[0])["id"], items[0]
        shared = self.community or self.without
        if shared or not item:
            owners = "?embed=owningCollection" + "/parentCommunity" * 6 if shared else ""
            item = await ask(self.api + "/core/items/" + uuid + owners)
        found = self.parse(item)
        need(rid in (found["id"], found["handle"]))
        # On a shared service, the owners decide. A search also finds items mapped in by others.
        owner, owners = get(get(item, "_embedded"), "owningCollection"), []
        while owner:
            owners.append(get(owner, "uuid"))
            owner = get(get(owner, "_embedded"), "parentCommunity")
        need(not shared or owners and self.without not in owners and self.community in [None, *owners], "unavailable")
        return found


# --- Dataverse ----------------------------------------------------------------
# https://guides.dataverse.org/en/latest/api/search.html
class Dataverse:
    search_by = "by public keywords, best matches first. One matching word is enough, so the total also counts weak matches"
    help = "A dataset DOI from this repository."

    def __init__(self, campus):
        self.origin, self.collection, self.without = campus["origin"], campus.get("collection"), campus.get("without")
        # A copy of another repository's record keeps its own DOI prefix.
        self.prefixes = tuple(p.lower() for p in campus.get("dois", [""]))
        if self.collection:
            self.note = "Search can also list datasets that this collection only links to. Read the record to confirm it."

    def normalize(self, rid):
        text = trim(rid)
        page = urllib.parse.urlsplit(text)
        if page.scheme + "://" + page.netloc == self.origin and page.path == "/dataset.xhtml":
            text = one(urllib.parse.parse_qs(page.query).get("persistentId")) or ""
        doi = doi_of(text)
        need(doi and doi.lower().startswith(self.prefixes), "invalid")
        return doi

    def page(self, doi):
        return self.origin + "/dataset.xhtml?" + form_encode([("persistentId", "doi:" + doi)])

    def parse(self, item):
        need(get(item, "type") == "dataset" and get(item, "published_at"))
        need(get(item, "versionState") in (None, "RELEASED"), "unavailable")
        need(not self.without or get(item, "identifier_of_dataverse") != self.without, "unavailable")
        doi = self.normalize(get(item, "global_id") or "")
        return result(doi, get(item, "name"), self.page(doi), doi=doi, permalink="https://doi.org/" + doi,
                      **people(get(item, "authors")), date=clean(get(item, "published_at"), 40),
                      summary=clean(get(item, "description"), 1400) or None)

    async def find(self, ask, query, limit, start):
        # Harvested entries are copies of other repositories' records.
        pairs = [("q", query), ("type", "dataset"), ("fq", "isHarvested:false"), ("per_page", text_of(limit)),
                 ("start", text_of(start))]
        if self.collection:
            pairs.append(("subtree", self.collection))  # An unknown collection is an HTTP 400, not a wider search.
        if self.without:
            pairs.append(("fq", "-identifierOfDataverse:" + self.without))
        body = await ask(self.origin + "/api/search?" + form_encode(pairs))
        need(get(body, "status") == "OK")
        return rows_of(get(get(body, "data"), "items")), get(body["data"], "total_count")

    async def search(self, ask, query, limit, page):
        rows, total = await self.find(ask, words(query), limit, (page - 1) * limit)
        return {"rows": rows, "parse": self.parse, "total": total}

    async def record(self, ask, doi):
        body = await ask(self.origin + "/api/datasets/:persistentId/versions/:latest-published?" + form_encode([
            ("persistentId", "doi:" + doi), ("excludeFiles", "true"), ("returnOwners", "true")]))
        data = get(body, "data")
        need(get(body, "status") == "OK" and get(data, "versionState") == "RELEASED", "unavailable")
        need((doi_of(get(data, "datasetPersistentId")) or "").lower() == doi.lower())
        # On a shared service, the collections that hold the dataset decide.
        owner, owners = get(data, "isPartOf"), []
        while owner:
            owners.append(text_of(get(owner, "identifier")).lower())
            owner = get(owner, "isPartOf")
        need(self.collection in [None, *owners]
             and (not self.without or owners and self.without.lower() not in owners), "unavailable")
        fields = {get(f, "typeName"): get(f, "value")
                  for f in rows_of(get(get(get(data, "metadataBlocks"), "citation"), "fields"))}
        authors, numbers = fields.get("author"), [count_of(get(data, n)) for n in ("versionNumber", "versionMinorNumber")]
        return result(doi, fields.get("title"), self.page(doi), doi=doi, permalink="https://doi.org/" + doi,
                      **people([get(get(a, "authorName"), "value") for a in authors] if isinstance(authors, list) else []),
                      date=clean(first(get(data, "publicationDate"), get(data, "releaseTime")), 40) or None,
                      version=None if None in numbers else "%d.%d" % tuple(numbers),
                      summary=clean(get(get(one(fields.get("dsDescription")), "dsDescriptionValue"), "value"), 1400) or None)


# --- Dryad --------------------------------------------------------------------
# https://github.com/datadryad/dryad-app/blob/main/public/openapi.yml
class Dryad:
    help = "A Dryad dataset DOI with an author from this university."
    origin = "https://datadryad.org"

    def __init__(self, campus):
        self.ror = campus["ror"]

    def normalize(self, rid):
        doi = doi_of(re.sub(r"^https://datadryad\.org/dataset/(?=doi:)", "", urllib.parse.unquote(trim(rid))))
        # Dryad blocks a client for a month if a path contains one of these.
        need(doi and not re.search(r"\.php|wp-|wordpress", doi, re.I), "invalid")
        return doi

    def parse(self, row):
        # A published dataset stays public while curators check it again.
        need(get(row, "visibility") == "public" and not get(row, "message")
             and text_of(get(row, "curationStatus")).lower() not in ("withdrawn", "retracted"), "unavailable")
        doi, authors = doi_of(get(row, "identifier")), rows_of(get(row, "authors"))
        need(doi)
        need(any(self.ror == get(a, "affiliationROR")
                 or any(self.ror == get(x, "identifier") for x in get(a, "affiliations") or [])
                 for a in authors), "unavailable")
        # Author email addresses in the response are never copied.
        writers = [" ".join(p for p in (get(a, "firstName"), get(a, "lastName")) if isinstance(p, str)) for a in authors]
        return result(doi, get(row, "title"), self.origin + "/dataset/doi:" + doi, doi=doi,
                      permalink="https://doi.org/" + doi, **people(writers), date=clean(get(row, "publicationDate"), 40) or None,
                      version=count_of(get(row, "versionNumber")),
                      status=clean(get(row, "curationStatus"), 40) or None,  # An embargo ends on the date above.
                      summary=clean(get(row, "abstract"), 1400) or None)

    async def search(self, ask, query, limit, page):
        data = await ask(self.origin + "/api/v2/search?" + form_encode([
            ("q", words(query)), ("affiliation", self.ror), ("per_page", text_of(limit)), ("page", text_of(page))]))
        return {"rows": rows_of(get(get(data, "_embedded"), "stash:datasets")), "parse": self.parse,
                "total": get(data, "total")}

    async def record(self, ask, doi):
        found = self.parse(await ask(self.origin + "/api/v2/datasets/" + path_part("doi:" + doi)))
        need(found["doi"].lower() == doi.lower())
        return found


# --- Figshare for institutions ------------------------------------------------
# https://docs.figshare.com/#articles_search
class Figshare:
    help = "An item number, item URL or DOI from this repository. A DOI ending in .v2 reads that version."
    origin = "https://api.figshare.com"
    client_key = "figshare"  # The shared client allows a POST only to Figshare's public search.
    search_by = ("by words in an item's main fields, such as its title and description, newest first. An item must have them "
                 "all. Short and common words, and any after the eleventh, are left out")
    skipped = frozenset("and are but for into not such that the their then there these they this was will with".split())

    def __init__(self, campus):
        self.institution, self.site, self.doi = campus["institution"], campus["site"], campus["doi"]

    def normalize(self, rid):
        """An item number, with .vN when the caller asked for one version."""
        text, item, version = trim(rid), r"([1-9][0-9]{3,11})", r"([1-9][0-9]{0,4})"
        found = (re.fullmatch(item + r"(?:\.v" + version + ")?", text)
                 or re.fullmatch(re.escape(self.site) + r"/articles/(?:[a-z_]+/)?[^/?#]+/" + item + "(?:/" + version + ")?", text)
                 or re.fullmatch(re.escape(self.doi) + item + r"(?:\.v" + version + ")?", doi_of(text) or "", re.I))
        need(found, "invalid")
        return found[1] + (".v" + found[2] if found[2] else "")

    def parse(self, item):
        rid, url, doi = count_of(get(item, "id")), get(item, "url_public_html"), doi_of(get(item, "doi"))
        need(rid and get(item, "published_date") and get(item, "is_public") is not False
             and get(item, "status") in (None, "public"), "unavailable")
        # The address goes to the user as it is, so it must not hide a line break or other text.
        need(isinstance(url, str) and url.startswith(self.site + "/articles/") and url.isprintable() and " " not in url,
             "unavailable")
        return result(text_of(rid), get(item, "title"), url, doi=doi,
                      permalink="https://doi.org/" + doi if doi else url, version=count_of(get(item, "version")),
                      **people([get(a, "full_name") for a in get(item, "authors") or []]),
                      date=clean(get(item, "published_date"), 40),
                      fileStatus=("confidential" if get(item, "is_confidential") else "embargoed" if get(item, "is_embargoed")
                                  else None),
                      type=clean(get(item, "defined_type_name"), 80) or None,
                      summary=clean(get(item, "description"), 1400) or None)

    async def search(self, ask, query, limit, page):
        # Figshare wants the field named for each word. Without it, a live search listed ten unrelated papers and not the
        # item with both words in its title. It reads a space as OR, takes an apostrophe for a quotation mark in its newer
        # version, and allows ten operators. An item must have every word that is sent, so short and common words are left
        # out: one that Figshare does not index would empty the result. Its guide does not say which words those are.
        text = " ".join(w.strip("._") for w in words(query).replace("'", " ").split()).split()
        need(text, "invalid")
        useful = [w for w in text if len(w) > 2 and w not in self.skipped] or text
        body = core.to_json({"search_for": " AND ".join(":search_term: " + w for w in useful[:11]),
                             "institution": self.institution, "page": page, "page_size": limit})
        return {"rows": rows_of(await ask(self.origin + "/v2/articles/search", "POST", body)), "parse": self.parse,
                "total": None}  # Figshare does not report a total.

    async def record(self, ask, rid):
        item, _, version = rid.partition(".v")
        found = self.parse(await ask(self.origin + "/v2/articles/" + item + ("/versions/" + version if version else "")))
        need(found["id"] == item and (not version or text_of(found["version"]) == version))
        return dict(found, id=rid)


# --- eScholarship -------------------------------------------------------------
# https://github.com/eScholarship/escholAPI/blob/master/lib/access/accessSchema.rb
# Abstracts are outside the open metadata policy, so they are not read.
class EScholarship:
    # One limit of two requests a minute for all campuses. The site's code asks every program to leave 4 seconds in between:
    # https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/server.rb#L387
    shared = 4500  # Half a second to spare, because a request leaves a moment after its turn is taken.
    help = "An eScholarship item URL, ARK or qt number from this campus."
    search_by = ("by the item's own keywords, newest first. Separate several keywords with commas; an item must have "
                 "them all. Titles and full text are not searched")
    origin = "https://escholarship.org"
    whole = True  # Every answer starts with the first hit, so page 2 of five is the same request as page 1 of ten.
    fields = "id status title published authors(first:%d){total nodes{name}}"

    def __init__(self, campus):
        self.unit = campus["unit"]

    def normalize(self, rid):
        found = re.fullmatch(r"(?:https://escholarship\.org/(?:uc/item/|ark:/13030/qt)|ark:/13030/qt|qt)?([0-9a-z]{8})",
                             trim(rid))
        need(found, "invalid")
        return found[1]

    def parse(self, item):
        rid = re.fullmatch(r"ark:/13030/qt([0-9a-z]{8})", get(item, "id") or "")
        need(rid)
        need(get(item, "status") == "PUBLISHED", "unavailable")
        authors = get(item, "authors")
        return result(rid[1], get(item, "title"), self.origin + "/uc/item/" + rid[1],
                      **dict(people([get(a, "name") for a in get(authors, "nodes") or []]),
                             authorCount=count_of(get(authors, "total"))), date=clean(get(item, "published"), 40) or None)

    async def ask_graph(self, ask, query):
        data = await ask(self.origin + "/graphql?" + form_encode([("query", query)]))
        need(not get(data, "errors") and isinstance(get(data, "data"), dict))
        return data["data"]

    async def search(self, ask, query, limit, page):
        text = re.sub(r'[%_"\\\s]+', " ", query)
        tags = [core.to_json("keyword:" + trim(part)) for part in text.split(",") if re.search(r"\w", part)]
        # The server takes "mutation (" for a write command and refuses the whole request.
        need(tags and not re.search(r"\bmutation\s*\(", text, re.I), "invalid")
        # One request serves any page: the API returns up to 500 items, and pages end at 250.
        data = await self.ask_graph(ask, '{unit(id:"%s"){items(first:%d,tags:[%s]){total nodes{%s}}}}'
                                    % (self.unit, page * limit, ",".join(tags), self.fields % 5))
        items = get(get(data, "unit"), "items")
        return {"rows": rows_of(get(items, "nodes"))[(page - 1) * limit:], "parse": self.parse,
                "total": get(items, "total")}

    async def record(self, ask, rid):
        parents = "parents{id " * 6 + "}" * 6
        data = await self.ask_graph(ask, '{item(id:"ark:/13030/qt%s"){%s units{id %s}}}'
                                    % (rid, self.fields % 30, parents))
        item = get(data, "item")
        need(item, "unavailable")
        found = self.parse(item)
        need(found["id"] == rid)
        # The campus must be one of the item's units or one of their parents.
        level = get(item, "units") or []
        while level and not any(get(u, "id") == self.unit for u in level):
            level = [p for u in level for p in get(u, "parents") or []]
        need(level, "unavailable")
        return found


# --- Princeton Data Commons ---------------------------------------------------
# https://github.com/pulibrary/pdc_discovery/blob/main/app/controllers/catalog_controller.rb
class DataCommons:
    help = "A Princeton Data Commons DOI, record URL or doi-… identifier."
    note = "Search can also list withdrawn works. Read the record before you cite it."

    def __init__(self, campus):
        self.base = campus["base"]

    def normalize(self, rid):
        text = re.sub("^" + re.escape(self.base) + "/(?:catalog|doi)/", "", trim(rid))
        doi = doi_of(text)
        text = "doi-" + re.sub(r"[./]", "-", doi.lower()) if doi else text
        need(re.fullmatch(r"doi-10-[0-9]{4,9}-[A-Za-z0-9_-]{1,120}", text), "invalid")
        return text

    def parse(self, row):
        rid, found = self.normalize(get(row, "id") or ""), get(row, "attributes")

        def value(field):
            return get(get(get(found, field), "attributes"), "value")
        return result(rid, get(found, "title"), self.base + "/catalog/" + rid,
                      date=clean(value("issue_date_ssim"), 40) or None, type=clean(value("genre_ssim"), 80) or None)

    async def search(self, ask, query, limit, page):
        data = await ask(self.base + "/catalog.json?" + form_encode([
            ("q", words(query)), ("search_field", "all_fields"), ("page", text_of(page)), ("per_page", text_of(limit))]))
        return {"rows": rows_of(get(data, "data")), "parse": self.parse,
                "total": get(get(get(data, "meta"), "pages"), "total_count")}

    async def record(self, ask, rid):
        # The raw record is the one JSON view that shows whether a work is approved or withdrawn.
        try:
            row = await ask(self.base + "/catalog/" + path_part(rid) + "/raw.json")
        except FinderError as error:  # This site redirects an unknown ID to its "not found" page.
            raise FinderError("unavailable") if error.code == "redirect" else error
        need(get(row, "id") == rid)
        need(get(row, "state_ssi") == "approved", "unavailable")
        doi = next((d for d in map(doi_of, get(row, "uri_ssim") or []) if d), None)
        return result(rid, one(get(row, "title_tesim")), self.base + "/catalog/" + rid, doi=doi,
                      permalink="https://doi.org/" + doi if doi else None, **people(get(row, "author_tesim")),
                      date=clean(one(get(row, "issue_date_ssim")), 40) or None,
                      version=clean(one(get(row, "version_number_ssi")), 20) or None,
                      type=clean(one(get(row, "genre_ssim")), 80) or None,
                      summary=clean(one(get(row, "description_tsim")), 1400) or None)


# --- InvenioRDM ---------------------------------------------------------------
# https://inveniordm.docs.cern.ch/reference/rest_api_drafts_records/
class Invenio:
    help = "A record ID such as abcde-12345, or a record URL from this repository."

    def __init__(self, campus):
        self.origin = campus["origin"]

    def normalize(self, rid):
        found = re.fullmatch("(?:" + re.escape(self.origin) + "/records/)?([a-z0-9]{5}-[a-z0-9]{5})", trim(rid), re.I)
        need(found, "invalid")
        return found[1].lower()

    def parse(self, item):
        rid, metadata = self.normalize(get(item, "id") or ""), get(item, "metadata")
        need(get(item, "is_published") is True and get(get(item, "access"), "record") == "public", "unavailable")
        doi = doi_of(get(get(get(item, "pids"), "doi"), "identifier"))
        return result(rid, get(metadata, "title"), self.origin + "/records/" + rid, doi=doi,
                      permalink="https://doi.org/" + doi if doi else None,
                      **people([get(get(c, "person_or_org"), "name") for c in get(metadata, "creators") or []]),
                      date=clean(get(metadata, "publication_date"), 40) or None,
                      type=clean(get(get(get(metadata, "resource_type"), "title"), "en"), 80) or None,
                      summary=clean(get(metadata, "description"), 1400) or None)

    async def search(self, ask, query, limit, page):
        hits = get(await ask(self.origin + "/api/records?" + form_encode([
            ("q", words(query)), ("size", text_of(limit)), ("page", text_of(page))])), "hits")
        return {"rows": rows_of(get(hits, "hits")), "parse": self.parse, "total": get(hits, "total")}

    async def record(self, ask, rid):
        found = self.parse(await ask(self.origin + "/api/records/" + rid))
        need(found["id"] == rid)
        return found


# --- RUcore -------------------------------------------------------------------
# https://rucore.libraries.rutgers.edu/api/?api=search
class RUcore:
    help = "A rutgers-lib number, or a record URL from this repository."
    note = ("The site searches the theses of every Rutgers campus together. Only New Brunswick's are shown, so a page can be "
            "short or empty, and the total counts them all.")

    def __init__(self, campus):
        self.origin, self.portal, self.collections = campus["origin"], campus["portal"], set(campus["collections"])

    def normalize(self, rid):
        found = re.fullmatch("(?:" + re.escape(self.origin) + "/)?rutgers-lib[:/]([1-9][0-9]{0,8})/?", trim(rid))
        need(found, "invalid")
        return "rutgers-lib:" + found[1]

    def owners(self, row):
        """The collections that a record names."""
        found = (get(get(part, "@attributes"), "id") for part in many(get(get(row, "system"), "partOf")))
        return {name for name in found if isinstance(name, str) and name}

    def parse(self, row):
        rid = self.normalize(get(get(row, "@attributes"), "recordid") or "")
        need(self.owners(row) & self.collections, "unavailable")
        metadata, tags = get(row, "metadata"), get(row, "metatags")
        doi = doi_of(get(tags, "citation_doi"))
        return result(rid, get(get(metadata, "titleInfo"), "display"), self.origin + "/" + rid.replace(":", "/") + "/",
                      doi=doi, permalink="https://doi.org/" + doi if doi else None,
                      **people(many(get(tags, "citation_author"))),
                      date=clean(get(get(metadata, "dateDegree"), "display"), 40) or None,
                      type=clean(get(tags, "citation_dissertation_name"), 80) or None,
                      summary=clean(get(get(metadata, "abstract"), "display"), 1400) or None)

    async def rows(self, ask, method, *pairs):
        data = await ask(self.origin + "/api/search/" + method + "/?" + form_encode([
            ("key", self.portal), *pairs, ("output", "json")]))
        need(isinstance(get(data, "@attributes"), dict))
        found = get(data, "results")
        return many(get(found, "result")), get(get(found, "@attributes"), "total")

    async def search(self, ask, query, limit, page):
        text = " ".join(w for w in words(query).split() if w not in ("and", "or", "not"))  # Operators on this site.
        need(text, "invalid")
        # The site sends 10, 25 or 50 rows. Its search found nothing when it was limited to this campus's schools.
        rows, total = await self.rows(ask, "query", ("q1", text), ("q1field", "object"), ("orderby", "relevance"),
                                      ("numresults", "10"), ("start", text_of((page - 1) * limit + 1)))
        need(isinstance(total, str) and re.fullmatch("[0-9]{1,9}", total))
        # Leave out other campuses here. A row that names no collection stays in and is reported as unverified.
        owners = [(row, self.owners(row)) for row in rows[:limit]]
        return {"rows": [row for row, names in owners if not names or names & self.collections], "parse": self.parse,
                "total": int(total)}

    async def record(self, ask, rid):
        rows, _ = await self.rows(ask, "record", ("id[]", rid))
        need(len(rows) == 1, "unavailable")
        found = self.parse(rows[0])
        need(found["id"] == rid)
        return found


# --- Library catalogs on Ex Libris Alma ---------------------------------------
# https://developers.exlibrisgroup.com/alma/integrations/sru/
class Alma:
    """The catalog holds every book that the library owns, so each request names its collection of theses."""
    xml = True
    help = "A catalog number (MMS ID) from this tool's search, or its record URL."
    note = "The library lists hits by title, not by best match, so use specific words."
    names = {"s": "http://www.loc.gov/zing/srw/", "m": "http://www.loc.gov/mods/v3"}

    def __init__(self, campus):
        self.origin, self.pages = campus["origin"], campus["pages"]
        self.service = self.origin + "/view/sru/" + campus["library"] + "?"
        self.within = campus["within"] + " and alma.mms_tagSuppressed=false and "

    def normalize(self, rid):
        text, site = trim(rid), self.pages.split("?")[0] + "?"
        if text.startswith(site):  # The library's own addresses name the record anywhere in the query.
            text = one(urllib.parse.parse_qs(text[len(site):]).get("docid")) or ""
        found = re.fullmatch("(?:alma)?(99[0-9]{6,17})", text)
        need(found, "invalid")
        return found[1]

    def texts(self, parent, *paths):
        return [trim(e.text) for path in paths for e in parent.findall(path, self.names) if trim(e.text or "")]

    def parse(self, row):
        rid = self.normalize(one(self.texts(row["xml"], "s:recordIdentifier")) or "")
        work = row["xml"].find("s:recordData/m:mods", self.names)
        need(work is not None)
        title = next((t for t in work.findall("m:titleInfo", self.names) if not t.get("type")), None)
        need(title is not None)
        title = [" ".join(self.texts(title, "m:nonSort", "m:title")), *self.texts(title, "m:subTitle")]
        authors = []
        for name in work.findall("m:name[@type='personal']", self.names):
            roles = {text.strip(" .,").lower() for text in self.texts(name, "m:role/m:roleTerm")}
            if roles & {"author", "aut"} or not roles and name.get("usage") == "primary":  # Not the advisors.
                authors += self.texts(name, "m:namePart")[:1]  # A second part is a year of birth.
        dates = self.texts(work, "m:originInfo/m:dateIssued", "m:originInfo/m:dateCreated")
        access = self.texts(work, "m:accessCondition[@type='restriction on access']")  # Names an embargo.
        return result(rid, ": ".join(filter(None, title)), self.pages + rid, **people(authors),
                      date=one(re.findall("[0-9]{4}", " ".join(dates))), fileStatus=clean(one(access), 200) or None,
                      summary=clean(one(self.texts(work, "m:abstract")), 1400) or None)

    def legal(self, found):
        """A space for a character that XML forbids. It keeps the words on both sides apart."""
        code = int(found[1]) if found[1] else int(found[2], 16) if found[2] else 0
        allowed = code in (9, 10, 13) or 31 < code < 0xD800 or 0xDFFF < code < 0xFFFE or 0xFFFF < code < 0x110000
        return found[0] if allowed else " "

    async def rows(self, ask, query, start, size):
        text = await ask(self.service + urllib.parse.urlencode({
            "version": "1.2", "operation": "searchRetrieve", "recordSchema": "mods", "startRecord": start,
            "maximumRecords": size, "query": self.within + query}, quote_via=urllib.parse.quote))
        # One forbidden character in one record would hide the whole answer. It can come as it is or spelled out, as in &#12;.
        root = tree(re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]|&#(?:([0-9]{1,8})|x([0-9A-Fa-f]{1,8}));", self.legal, text))
        need(root.tag == "{%s}searchRetrieveResponse" % self.names["s"], "format")  # A login page can be proper XML too.
        total = root.findtext("s:numberOfRecords", "", self.names)
        # A search that the library did not understand comes back with a count of zero and a diagnostic.
        need(re.fullmatch("[0-9]{1,9}", total) and not any(e.tag.endswith("}diagnostic") for e in root.iter()))
        return [{"xml": record} for record in root.findall("s:records/s:record", self.names)], int(total)

    async def search(self, ask, query, limit, page):
        rows, total = await self.rows(ask, 'alma.all_for_ui all "' + words(query) + '"', (page - 1) * limit + 1, limit)
        need(rows or total <= (page - 1) * limit)  # A count without its records is not an empty page.
        return {"rows": rows, "parse": self.parse, "total": total}

    async def record(self, ask, rid):
        rows, _ = await self.rows(ask, "alma.mms_id==" + rid, 1, 2)
        need(len(rows) == 1, "unavailable")
        found = self.parse(rows[0])
        need(found["id"] == rid)
        return found


KINDS = {"dspace": DSpace, "dataverse": Dataverse, "dryad": Dryad, "figshare": Figshare, "escholarship": EScholarship,
         "datacommons": DataCommons, "invenio": Invenio, "rucore": RUcore, "alma": Alma}


# --- One campus as an MCP server ----------------------------------------------
def watched(fetch, client):
    """Rest the source after a refusal. The shared client reports a refused lookup (403) like an
    unknown record (404), and it hides where a redirect goes. It also reads JSON only, so an XML
    answer reaches it as one JSON string."""
    def quoted(chunks):
        data = b""
        for chunk in chunks:
            data += chunk
            if len(data) > 4000000:
                raise core.TooLarge()
        yield core.to_json(data.decode("utf-8", "replace").lstrip("\ufeff")).encode()

    def ask(url, deadline, method="GET", body=None, headers=None):
        if client.xml:
            headers = dict(headers or {}, Accept="application/xml, text/xml")
        response = fetch(url, deadline, method, body, headers)
        moved = 300 <= response.status < 400 and "/not_found" not in (response.headers.get("location") or "")
        # A 401 or 404 can mean one hidden or unknown record. From a library search it means that the search is closed.
        if response.status in REFUSALS or moved or client.xml and response.status in (401, 404, 410):
            client.pause_until = core.now_ms() + HOUR
        if client.xml and response.status == 200:
            response.chunks = quoted(response.chunks)
        return response
    return ask


def options(campus):
    """Search and record tools for one campus, on the shared Finder core. Citation, comparison
    and draft tools stay out until the campus passes live acceptance."""
    source = KINDS[campus["kind"]](campus)
    key, name = campus["id"], campus["repository"] + " (" + campus["school"] + ")"
    origin = getattr(source, "origin", None) or "/".join(campus.get("api", campus.get("base", "")).split("/")[:3])
    host, shared = urllib.parse.urlsplit(origin).hostname, getattr(source, "shared", 0)
    client = core.Client(origin, getattr(source, "client_key", key), 0 if shared else campus.get("interval", 2200))
    client.xml = getattr(source, "xml", False)

    def check_limit():  # The shared client asks this again after every wait, right before a request leaves.
        core.Client.check_limit(client)
        need(not rests(host), "busy")
    client.check_limit = check_limit
    cache = core.RecordCache()
    tools = core.repository_tools(key, name, source.help, getattr(source, "search_by", "by public keywords"))[:2]
    for tool in tools:  # Some providers ask every app to show their terms and its independence.
        tool["description"] += campus.get("terms", "")

    async def ask(*request):
        wait = take_turn(host, shared)
        if wait:
            await core.sleep(wait / 1000)
        if campus.get("interval"):  # The site asks for a pause between any two requests. The client lets two leave together.
            client.next_slot = max(client.next_slot, core.now_ms() + client.interval)
        return await client.request_json(*request)

    async def guarded(work, refusals):
        """Rest for an hour or longer when the source refuses, throttles, moves away or answers with
        a page that is not JSON, which is often an access challenge. Never retry or work around it."""
        try:
            return await work
        except FinderError as error:
            if error.code not in refusals and client.pause_until <= core.now_ms():
                raise
            client.pause_until = max(client.pause_until, core.now_ms() + HOUR)
            take_turn(host, shared, client.pause_until)
            raise FinderError("busy" if error.code == "busy" else "offline") from None

    async def invoke(tool, args):
        need(not campus.get("hold"), "hold")
        core.validate(tool, args, trim_ids=True)
        client.check_limit()  # A cached record must never bypass a provider cooldown.
        if tool["name"] == key + "_search":
            limit, page = core.num(args.get("limit", 5)), core.num(args.get("page", 1))
            query = trim(args["query"])
            need(not core.private_query(query), "privateQuery")
            answer = await guarded(source.search(ask, query, limit, page), ("unavailable", "redirect", "format"))
            found = core.search_page(answer, page, limit)
            if not found["records"] and (page - 1) * limit < (found["reportedTotal"] or 0):
                found["warnings"].append("The repository counts %d results, but none could be shown on this page."
                                         % found["reportedTotal"])
            found["warnings"] += [n for n in (getattr(source, "note", None), campus.get("note")) if n]
            return dict({"repository": name}, **found)
        rid = source.normalize(args["id"])

        async def load():
            # "unavailable" is a normal answer for one unknown or hidden record.
            return await guarded(source.record(ask, rid), ("redirect", "format"))
        hit = await cache.get(rid.lower(), load, args.get("refresh"))
        return {"repository": name, "record": hit["value"], "lookup": hit["lookup"]}

    explain = core.error_handler(source.help, name)

    def message(error):
        code = "invalid" if isinstance(error, core.PublicError) else getattr(error, "code", None)
        if code == "hold":
            return "This repository is on hold, so nothing was sent. " + campus["hold"]
        if code == "invalid":  # The shared text also describes the citation tools.
            wrong = str(error) + " " if isinstance(error, core.PublicError) else ""  # Such as an unknown language.
            return wrong + core.say(
                "Use public keywords, a limit of 1–10 and page 1–25 for search, or one exact id for lookup.") + " " + source.help
        return explain(error)

    return {"serverInfo": {"name": key.replace("_", "-") + "-finder", "title": "Finder for " + name,
                           "version": campus.get("version", "0.1.0")},
            "tools": tools, "invoke": invoke, "errorMessage": message, "client": client}


def main():
    every = {c["key"]: c for c in campuses()}
    if len(sys.argv) < 2:
        for key, campus in every.items():
            state = " (on hold)" if campus.get("hold") else " (no Finder)" if campus.get("blocked") else ""
            print(key + "  " + campus["school"] + ": " + campus["repository"] + state)
        return
    campus = every.get(sys.argv[1], {})
    if len(sys.argv) > 2 or campus.get("blocked") or not campus:
        sys.exit(campus.get("blocked") or "Usage: finders.py <campus>. Run it without a campus to list them.")
    server = options(campus)
    core.fetch = watched(core.fetch, server["client"])
    core.serve(server)


if __name__ == "__main__":
    main()
