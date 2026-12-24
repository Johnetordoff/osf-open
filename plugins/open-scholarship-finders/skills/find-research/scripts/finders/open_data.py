"""City, state and regional open data: the public catalogs of ten portals.

Socrata: https://dev.socrata.com/docs/other/discovery
CKAN: https://docs.ckan.org/en/latest/api/
data.json: https://resources.data.gov/resources/dcat-us/
ArcGIS Hub: https://gis.data.mass.gov/api/search/definition/
DVRPC traffic counts: https://catalog.dvrpc.org/dataset/dvrpc-traffic-count-locations

A catalog entry describes a dataset. No rows of a dataset are read, except one traffic count at DVRPC.
"""
import re
import unicodedata
from datetime import datetime, timedelta

from finder_core import FinderError, I, clean, form_encode, get, is_safe_integer, num, query_words, text_of, trim
from lookup import returned_id

SOCRATA = "https://api.us.socrata.com"
UUID = "[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
# Words that people add to a road name. DVRPC writes "wbroad st", so they would hide matches.
ROAD_WORDS = {"avenue", "ave", "count", "counts", "county", "highway", "road", "rd", "route", "st", "street", "traffic",
              "volume", "and", "at", "in", "near", "of", "on", "the"}


def day(value):
    """The date of a timestamp, which is text or milliseconds since 1970."""
    if is_safe_integer(value) and abs(value) < 6e13:
        return (datetime(1970, 1, 1) + timedelta(milliseconds=num(value))).date().isoformat()
    found = re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?![0-9])", value) if isinstance(value, str) else None
    return found.group() if found else None


def short(value, size=200):
    return clean(value, size) or None


def formats(rows):
    """The file formats of a dataset, each named once."""
    names = [clean(get(r, "format"), 20).upper() for r in rows] if isinstance(rows, list) else []
    return list(dict.fromkeys(n for n in names if n))[:20]


def entry(rid, title, url, catalog, **more):
    if not clean(title):
        raise FinderError("schema")
    return {"id": rid, "title": clean(title, 400), "url": url, "source": catalog, **more}


def identifier(pattern, site, folder, case=str.lower):
    """Accept an ID, or a link to it on the portal's own site."""
    whole = re.compile(rf"(?:https://{re.escape(site)}/{folder})?({pattern})(?:/[a-z_]{{0,20}})?", I)

    def normalize(rid):
        found = whole.fullmatch(trim(rid) if isinstance(rid, str) else "")
        if not found:
            raise FinderError("invalid")
        return case(found.group(1))
    return normalize


def only(rows, parse, rid):
    """The one row with this ID."""
    if not isinstance(rows, list):
        raise FinderError("schema")
    for row in rows:
        found = parse(row, True)
        if found["id"] == rid:
            return found
    raise FinderError("unavailable")


def provider(key, name, site, example, normalize, search, record, origin=None, **more):
    return {"key": key.replace("-", "_"), "name": name, "origin": origin or "https://" + site,
            "idHelp": "Use a dataset ID such as {example}, or its link on {site}.",
            "idHelpValues": {"example": example, "site": site},
            "normalize": normalize, "search": search, "record": record, **more}


# --- Socrata ------------------------------------------------------------------------
def socrata(key, name, site, example):
    normalize = identifier("[a-z0-9]{4}-[a-z0-9]{4}", site, r"(?:[^\s?#]{1,250}/)?")

    def dataset(row, detail=False):
        about, rights = get(row, "resource"), get(row, "metadata")
        if get(rights, "domain") != site:
            raise FinderError("unavailable")
        rid = returned_id(normalize, get(about, "id"))
        found = entry(rid, get(about, "name"), f"https://{site}/d/{rid}", name + " catalog",
                      type=short(get(about, "type")), publisher=short(get(about, "attribution")),
                      category=short(get(get(row, "classification"), "domain_category")),
                      dataUpdated=day(get(about, "data_updated_at")), updated=day(get(about, "updatedAt")),
                      license=short(get(rights, "license")))
        return dict(found, summary=short(get(about, "description"), 1500)) if detail else found

    async def find(request_json, *terms):
        return await request_json(SOCRATA + "/api/catalog/v1?" + form_encode([("domains", site), *terms]))

    async def search(request_json, query, limit, page):
        data = await find(request_json, ("search_context", site), ("q", query), ("limit", text_of(limit)),
                          ("offset", text_of(limit * (page - 1))))
        return {"rows": get(data, "results"), "parse": dataset, "total": get(data, "resultSetSize")}

    async def record(request_json, rid):
        return only(get(await find(request_json, ("ids", rid)), "results"), dataset, rid)
    return provider(key, name, site, example, normalize, search, record, origin=SOCRATA)


# --- Analyze Boston (CKAN) ----------------------------------------------------------
def boston(site="data.boston.gov"):
    actions = "https://" + site + "/api/3/action/"
    normalize = identifier("[a-z0-9][a-z0-9_-]{1,99}", site, "dataset/")

    def dataset(row, detail=False):
        rid, name = get(row, "id"), returned_id(normalize, get(row, "name"))
        if get(row, "private") is True or get(row, "state") != "active":
            raise FinderError("unavailable")
        if not isinstance(rid, str) or not re.fullmatch(UUID, rid):
            raise FinderError("schema")
        found = entry(rid, get(row, "title"), f"https://{site}/dataset/{name}", "Analyze Boston catalog", name=name,
                      publisher=short(get(get(row, "organization"), "title")), formats=formats(get(row, "resources")),
                      updated=day(get(row, "metadata_modified")), license=short(get(row, "license_title")))
        return dict(found, summary=short(get(row, "notes"), 1500)) if detail else found

    async def read(request_json, action, *terms):
        data = await request_json(actions + action + "?" + form_encode(terms))
        if get(data, "success") is not True:
            raise FinderError("schema")
        return get(data, "result")

    async def search(request_json, query, limit, page):
        found = await read(request_json, "package_search", ("q", query_words(query, slashes=False)),
                           ("rows", text_of(limit)), ("start", text_of(limit * (page - 1))))
        return {"rows": get(found, "results"), "parse": dataset, "total": get(found, "count")}

    async def record(request_json, rid):
        found = dataset(await read(request_json, "package_show", ("id", rid)), True)
        if rid not in (found["id"], found["name"]):
            raise FinderError("schema")
        return found
    return provider("analyze-boston", "Analyze Boston", site, "8048697b-ad64-4bfc-b090-ee00169f2323", normalize, search, record)


# --- OpenDataPhilly -----------------------------------------------------------------
def fold(text):
    plain = unicodedata.normalize("NFKD", text if isinstance(text, str) else "").casefold()
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c))))


def philly(site="opendataphilly.org"):
    """The whole catalog is one public file, so the search runs here."""
    normalize = identifier("[a-z0-9][a-z0-9_.-]{1,199}", site, "datasets/", case=str)  # Its links keep capitals.
    kept = []

    def dataset(row, detail=False):
        if get(row, "accessLevel") != "public":
            raise FinderError("unavailable")
        rid = returned_id(normalize, get(row, "identifier"))
        found = entry(rid, get(row, "title"), f"https://{site}/datasets/{rid}/", "OpenDataPhilly catalog",
                      publisher=short(get(get(row, "publisher"), "name")), formats=formats(get(row, "distribution")),
                      updated=day(get(row, "modified")), license=short(get(row, "license")))
        return dict(found, summary=short(get(row, "description"), 1500)) if detail else found

    async def catalog(request_json):
        if not kept:  # One run may search it several times.
            rows = get(await request_json(f"https://{site}/data.json"), "dataset")
            if not isinstance(rows, list) or not rows:
                raise FinderError("schema")
            kept.extend(rows)
        return kept

    async def search(request_json, query, limit, page):
        # "parks" also finds "park", and "park" finds "parking". Matches in the title come first.
        words = [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in fold(query).split()]
        if not words:
            raise FinderError("invalid")
        found = []
        for row in await catalog(request_json):
            title, tags = " " + fold(get(row, "title")), get(row, "keyword")
            text = " ".join([title, fold(get(row, "description")), fold(get(get(row, "publisher"), "name")),
                             *(fold(t) for t in (tags if isinstance(tags, list) else []))])
            if all(" " + w in text for w in words):
                found.append((-sum(" " + w in title for w in words), len(found), row))
        rows = [row for *_, row in sorted(found, key=lambda f: f[:2])]
        return {"rows": rows[limit * (page - 1):], "parse": dataset, "total": len(rows)}

    async def record(request_json, rid):
        for row in await catalog(request_json):
            if get(row, "identifier") == rid:
                return dataset(row, True)
        raise FinderError("unavailable")
    return provider("open-data-philly", "OpenDataPhilly", site, "bike-network-supporting-datasets", normalize, search, record,
                    searchBy="by public keywords. Every keyword must match")


# --- MassGIS (ArcGIS Hub) -----------------------------------------------------------
def massgis(site="gis.data.mass.gov"):
    items = f"https://{site}/api/search/v1/collections/dataset/items"
    normalize = identifier("[0-9a-f]{32}(?:_[0-9]{1,4})?", site, "datasets/")

    def dataset(row, detail=False):
        about = get(row, "properties")
        if get(about, "access") != "public":
            raise FinderError("unavailable")
        rid = returned_id(normalize, get(row, "id"))
        terms = short(get(about, "license"))
        found = entry(rid, get(about, "title"), f"https://{site}/datasets/{rid}", "MassGIS Data Hub catalog",
                      type=short(get(about, "type")), publisher=short(get(about, "source")),
                      created=day(get(about, "created")), updated=day(get(about, "modified")),
                      license=(short(get(about, "licenseInfo"), 600) if detail else None) or terms)
        return dict(found, summary=short(get(about, "description"), 1500) or short(get(about, "snippet"))) if detail else found

    async def search(request_json, query, limit, page):
        data = await request_json(items + "?" + form_encode([
            ("q", query), ("limit", text_of(limit)), ("startindex", text_of(limit * (page - 1) + 1))]))
        return {"rows": get(data, "features"), "parse": dataset, "total": get(data, "numberMatched")}

    async def record(request_json, rid):
        return only([await request_json(items + "/" + rid)], dataset, rid)
    return provider("massgis", "MassGIS Data Hub", site, "d61fe64bd5824eb3a678294e419a2597", normalize, search, record)


# --- DVRPC traffic counts (ArcGIS) --------------------------------------------------
def dvrpc(site="arcgis.dvrpc.org"):
    layer = f"https://{site}/portal/rest/services/transportation/TrafficCounts/FeatureServer/0/query?"

    def normalize(rid):
        found = re.fullmatch(r"[1-9][0-9]{0,8}", trim(rid) if isinstance(rid, str) else "")
        if not found:
            raise FinderError("invalid")
        return found.group()

    def count(row, detail=False):
        row = get(row, "attributes")
        rid = returned_id(normalize, text_of(get(row, "recordnum")))
        route = " ".join(short(text_of(v), 20) for v in (get(row, "rdprefix"), get(row, "route")) if v is not None) or None
        place = [short(get(row, k)) for k in ("road", "mun_name", "co_name")]
        found = entry(rid, "Traffic count: " + ", ".join([place[0] or route or "road not named", *filter(None, place[1:])]),
                      layer + form_encode([("where", "recordnum=" + rid), ("outFields", "*"), ("f", "html")]),
                      "DVRPC traffic counts", road=place[0], route=route, municipality=place[1], county=place[2],
                      counted=day(get(row, "setdate")), type=short(get(row, "type")),
                      reportedVolume=num(get(row, "volume")) if is_safe_integer(get(row, "volume")) else None)
        return dict(found, start=short(get(row, "fromlmt")), end=short(get(row, "tolmt")),
                    direction=short(get(row, "cntdir"))) if detail else found

    async def find(request_json, where, limit, start):
        data = await request_json(layer + form_encode([
            ("where", where), ("outFields", "*"), ("returnGeometry", "false"), ("orderByFields", "setdate DESC,recordnum DESC"),
            ("resultRecordCount", text_of(limit)), ("resultOffset", text_of(start)), ("f", "json")]))
        if not isinstance(get(data, "features"), list):
            raise FinderError("schema")
        return data["features"], get(data, "exceededTransferLimit") is True

    async def search(request_json, query, limit, page):
        # Letters and digits only, so that no word can change the filter.
        words = [w for w in re.findall(r"[0-9]+|[^\W\d_]{2,}", query.upper()) if w.lower() not in ROAD_WORDS]
        if not words:
            raise FinderError("invalid")
        named = "UPPER(road) LIKE '%{0}%' OR UPPER(mun_name) LIKE '%{0}%' OR UPPER(co_name) LIKE '%{0}%' OR rdprefix='{0}'"
        where = " AND ".join("(" + (f"route={int(w)} OR UPPER(road) LIKE '%{w}%'" if w.isdigit() and len(w) < 9
                                    else named.format(w)) + ")" for w in words[:8])
        start = limit * (page - 1)
        rows, more = await find(request_json, where, limit, start)
        # The layer says only whether there are more, so the total is known on the last page.
        total = None if more or start and not rows else start + len(rows)
        return {"rows": rows, "parse": count, "total": total}

    async def record(request_json, rid):
        return only((await find(request_json, "recordnum=" + rid, 5, 0))[0], count, rid)
    return provider("dvrpc", "DVRPC traffic counts", site, "187163", normalize, search, record,
                    searchBy="by road, route number, municipality or county", idHelpValues={},
                    idHelp="Use the record number of a traffic count, such as 187163.")


PROVIDERS = {
    "analyze-boston": boston(), "open-data-philly": philly(), "massgis": massgis(), "dvrpc": dvrpc(),
    **{key: socrata(key, *about) for key, about in {
        "cambridge-open-data": ("Cambridge Open Data", "data.cambridgema.gov", "vj95-me7d"),
        "connecticut-open-data": ("Connecticut Open Data", "data.ct.gov", "a2dg-ei3x"),
        "delaware-open-data": ("Delaware Open Data", "data.delaware.gov", "uf6s-32ap"),
        "new-jersey-open-data": ("New Jersey Open Data", "data.nj.gov", "k9xb-zgh4"),
        "nyc-open-data": ("NYC Open Data", "data.cityofnewyork.us", "c3uy-2p5r"),
        "open-new-york": ("Open New York State", "data.ny.gov", "9uuk-x7vh"),
    }.items()}}
