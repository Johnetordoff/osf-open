#!/usr/bin/env python3
"""Trace U.S. public research funding in public records.

Reads one JSON request, or a list of up to ten, on standard input and prints JSON. Python standard library
only. Papers and awards come from OpenAlex, and check_paper also reads Crossref. The lists of agencies,
funded repositories and official sites are in data/, so those lookups stay on the device. Nothing is saved.
"""
import json
import sys

if sys.version_info < (3, 10):
    print(json.dumps({"results": [{"error": "These scripts need Python 3.10 or newer. Nothing was looked up."}]}))
    sys.exit(2)

import re  # noqa: E402
import unicodedata  # noqa: E402
import urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves this folder out.
import web  # noqa: E402
from web import Missing, Problem, take, text, whole  # noqa: E402

ALEX, CROSSREF = "https://api.openalex.org/", "https://api.crossref.org/works/"
DOI = re.compile(r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.[0-9]{4,9}/[^\s?#%]{1,280})", re.I)
AWARD = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ./_()#-]{2,59}")
NIH = re.compile(r"(?:[1-9][ -]?)?([A-Z][A-Z0-9][0-9])?[ -]*([A-Z]{2})[ -]*([0-9]{5,6})(?:-[0-9]{2}[A-Z0-9]*)?", re.I)
NSF = re.compile(r"(?:NSF[ -]*)?(?:[A-Z]{2,4}[ -]*)?([0-9]{7})", re.I)
MOST = 100  # OpenAlex takes up to 100 funders in one search.
PAPER = "id,doi,display_name,publication_year,type,is_retracted,funders,awards"
GRANT = ("id,display_name,funder_award_id,funder,amount,currency,start_year,end_year,funding_type,provenance,"
         "landing_page_url,recipients,lead_investigator,funded_outputs_count")
# OpenAlex builds these award entries from what papers say. The others come from a funder's own list.
SAID_IN_PAPERS = ("work_funders", "work.grants")
UNKNOWN = "Records often leave funders out. A funder that is missing here is unknown, not ruled out."


def table(name, columns):
    rows = json.loads((HERE.parent / "data" / name).read_text(encoding="utf-8"))
    return [dict(zip(columns, row)) for row in rows]


# The agencies with the most papers in OpenAlex come first.
AGENCIES = table("agencies.json", ("code", "name", "level", "parent", "registry", "openalex"))
REPOSITORIES = table("repositories.json", ("id", "name", "url", "types", "agencies", "levels", "funders", "operated"))
PORTALS = table("portals.json", ("name", "url", "agency", "level", "category", "scope"))
BY_CODE = {a["code"].casefold(): a for a in AGENCIES}
BY_REGISTRY = {a["registry"]: a for a in AGENCIES if a["registry"]}
BY_OPENALEX = {a["openalex"]: a for a in AGENCIES if a["openalex"]}


# --- Agencies -----------------------------------------------------------------------
def fold(value):
    value = unicodedata.normalize("NFKD", value.casefold().replace("u.s.", "us"))
    return "".join(c if c.isalnum() else " " for c in value if not unicodedata.combining(c)).split()


def matches(query, *texts):
    """Whether every word of the query is there. A longer word may be part of one, as in USAspending."""
    known = fold(" ".join(texts))
    return all(word in known or len(word) > 4 and word in " ".join(known) for word in fold(query))


def brief(agency):
    return {k: agency[k] for k in ("code", "name", "level")}


def named(value):
    """One agency, by its code or its exact name."""
    value = text(value, "agency")
    found = BY_CODE.get(value.casefold()) or next((a for a in AGENCIES if fold(a["name"]) == fold(value)), None)
    if not found:
        raise Problem(f"No agency has the code or name {json.dumps(value[:80])}. Look it up with the action agencies.")
    return found


def family(agency):
    """An agency and the units under it."""
    inside, grew = {agency["code"]}, True
    while grew:
        more = {a["code"] for a in AGENCIES if a["parent"] in inside} - inside
        inside, grew = inside | more, bool(more)
    return [a for a in AGENCIES if a["code"] in inside]


def scope(request):
    """The OpenAlex funder IDs to search, and a sentence that says what they cover."""
    if request.get("agency") in (None, ""):
        chosen = [a for a in AGENCIES if a["openalex"]][:MOST]
        return chosen, f"The {MOST} U.S. public agencies and units with the most papers. Name an agency to search a smaller one."
    agency = named(request["agency"])
    units = family(agency)
    chosen = sorted((a for a in units if a["openalex"]), key=lambda a: a is not agency)[:MOST]
    if not chosen:
        raise Problem(f"OpenAlex has no entry for {agency['name']}. Look for its own site with the action portals.")
    known = sum(bool(a["openalex"]) for a in units)
    left = f" {known - len(chosen)} smaller units are left out." if known > len(chosen) else ""
    return chosen, f"{agency['name']}" + (f" and {len(chosen) - 1} units under it." if len(chosen) > 1 else ".") + left


def pages(request, rows, show, size=20):
    page = whole(request.get("page", 1), "page", 1, 1000)
    return {"total": len(rows), "page": page, "hasMore": page * size < len(rows),
            "records": [show(row) for row in rows[(page - 1) * size:page * size]]}


def level_of(request):
    level = request.get("level")
    if level not in (None, "federal", "state", "local", "territorial", "tribal"):
        raise Problem("level is federal, state, local, territorial or tribal.")
    return level


def agencies(request):
    take(request, (), ("query", "level", "page"))
    query, level = request.get("query") or "", level_of(request)
    found = [a for a in AGENCIES if level in (None, a["level"]) and matches(query and text(query, "query"), a["code"], a["name"])]
    return pages(request, found, lambda a: dict(
        brief(a), partOf=BY_CODE[a["parent"].casefold()]["name"] if a["parent"] else None, searchable=bool(a["openalex"])))


def repositories(request):
    take(request, (), ("query", "agency", "page"))
    query, codes = request.get("query") or "", None
    if request.get("agency"):
        codes = {a["code"] for a in family(named(request["agency"]))}
    found = [r for r in REPOSITORIES if (codes is None or codes & set(r["agencies"]))
             and matches(query and text(query, "query"), r["name"], *r["agencies"], *r["funders"])]

    def show(row):
        names = [BY_CODE[c.casefold()]["name"] if c.casefold() in BY_CODE else c for c in row["agencies"]]
        return dict(row, agencies=names, registry="https://www.re3data.org/repository/" + row["id"])
    return dict(pages(request, found, show),
                note="From re3data.org, 21 December 2026. An agency that funds a repository did not necessarily fund what is in it.")


def portals(request):
    take(request, (), ("query", "level", "page"))
    query, level = request.get("query") or "", level_of(request)
    found = [p for p in PORTALS if level in (None, p["level"])
             and matches(query and text(query, "query"), p["name"], p["agency"], p["category"], p["scope"])]
    return pages(request, found, dict, 60)


# --- Papers and awards --------------------------------------------------------------
def last(identifier):
    return str(identifier or "").rsplit("/", 1)[-1]


def clean(value, longest=300):
    value = " ".join(str(value or "").split())
    return value if len(value) <= longest else value[:longest].rstrip() + "…"


def funders(work, crossref=()):
    """Who the records name as a funder, with the award numbers they give."""
    found = {}

    def add(agency, name, number, where):
        key = agency["code"] if agency else " ".join(fold(name))
        entry = found.setdefault(key, {**(brief(agency) if agency else {"name": clean(name)}), "awards": [], "namedIn": []})
        number = re.sub("[\u2010-\u2015\u2212]", "-", clean(number, 80)).rstrip(".,;")
        if number and squeeze(number) not in map(squeeze, entry["awards"]):
            entry["awards"].append(number)
        if where not in entry["namedIn"]:
            entry["namedIn"].append(where)
    for f in work.get("funders") or ():
        add(BY_OPENALEX.get(last(f["id"])), f["display_name"], "", "OpenAlex")
    for a in work.get("awards") or ():
        add(BY_OPENALEX.get(last(a["funder_id"])), a["funder_display_name"], a["funder_award_id"], "OpenAlex")
    for f in crossref:
        agency = BY_REGISTRY.get(last(f.get("DOI")))
        for number in f.get("award") or [""]:
            add(agency, f.get("name") or "", number, "Crossref")
    return {"usPublicFunders": [f for f in found.values() if "code" in f],
            "otherFunders": [f for f in found.values() if "code" not in f and f["name"]]}


def squeeze(number):
    """An award number without the spaces and signs that papers write differently."""
    return re.sub(r"[\W_]+", "", number).upper()


def paper(work, crossref=()):
    doi = work.get("doi") or ""
    return {"title": clean(work.get("display_name")), "doi": doi.removeprefix("https://doi.org/") or None,
            "year": work.get("publication_year"), "type": work.get("type"), "retracted": work.get("is_retracted"),
            **funders(work, crossref), "source": doi or work.get("id")}


def listing(found, page, limit, show):
    total = found["meta"]["count"]
    return {"total": total, "page": page, "hasMore": page * limit < total, "records": [show(r) for r in found["results"]]}


def words(value):
    """A topic without the signs that OpenAlex reads as filters."""
    value = " ".join(re.sub(r"[^\w\s'-]", " ", text(value, "query", 200)).split())
    if not value:
        raise Problem("query has to hold a word to search for.")
    return value


def years(request, field):
    if request.get("year_from") is None and request.get("year_to") is None:
        return []
    first, final = (whole(request.get(k) if request.get(k) is not None else d, k, 1800, 2100)
                    for k, d in (("year_from", 1800), ("year_to", 2100)))
    return [f"{field}:{first}-{final}"]


def sizes(request, standard=10):
    return whole(request.get("page", 1), "page", 1, 100), whole(request.get("limit", standard), "limit", 1, 25)


def check_paper(request):
    take(request, ("doi",))
    given = DOI.fullmatch(text(request["doi"], "doi"))
    if not given:
        raise Problem("Give one DOI, such as 10.1038/sdata.2016.18.")
    doi, problems, work, record = given[1].lower(), {}, {}, {}
    for site in "OpenAlex", "Crossref":
        try:
            if site == "OpenAlex":
                work = web.read_json(ALEX + "works/doi:" + urllib.parse.quote(doi, safe="/:;()"), select=PAPER)
            else:
                record = web.read_json(CROSSREF + urllib.parse.quote(doi, safe=""))["message"]
        except Missing:
            pass
        except Problem as problem:
            problems[site] = str(problem)
    if not work and not record:
        raise Problem("No record of this DOI was found. " + (" ".join(problems.values()) or "OpenAlex and Crossref do not have it. "
                      "Check it for a typing mistake."))
    if not work:
        work = {"doi": "https://doi.org/" + doi, "display_name": (record.get("title") or [""])[0], "type": record.get("type"),
                "publication_year": ((record.get("issued") or {}).get("date-parts") or [[None]])[0][0]}
    result = paper(work, record.get("funder") or ())
    named_any = result["usPublicFunders"] or result["otherFunders"]
    result["note"] = UNKNOWN if named_any else (
        "These records name no funder. That leaves the funding unknown. The paper's own funding statement may name one.")
    return dict(result, **({"notChecked": problems} if problems else {}))


def spellings(number):
    """The ways to write one award number. Papers give NIH and NSF numbers in several."""
    found = [number, number.upper(), re.sub(r"[ -]+", "", number).upper()]
    nih, nsf = NIH.fullmatch(number), NSF.fullmatch(number)
    if nih:
        activity, institute, serial = (nih[1] or "").upper(), nih[2].upper(), nih[3].zfill(6)
        cores = [institute + serial, f"{institute} {serial}", f"{institute}-{serial}"]
        found += cores + ([a + c for a in (activity, activity + " ", activity + "-") for c in cores] if activity else [])
    if nsf:
        found.append(nsf[1])
    return list(dict.fromkeys(found))


def grant(award):
    agency, person = BY_OPENALEX.get(last(award["funder"]["id"])), award.get("lead_investigator") or {}
    place = (person.get("affiliation") or {}).get("name")
    return {"number": award["funder_award_id"], "title": clean(award.get("display_name")) or None,
            "funder": brief(agency) if agency else {"name": award["funder"]["display_name"]},
            "amount": award.get("amount"), "currency": award.get("currency"), "from": award.get("start_year"),
            "to": award.get("end_year"), "type": award.get("funding_type"),
            "leadInvestigator": clean(f"{person.get('given_name') or ''} {person.get('family_name') or ''}") or None,
            "institution": place, "papersLinked": award.get("funded_outputs_count"), "listedBy": award.get("provenance"),
            "source": award.get("landing_page_url") or award["id"]}


def trace_award(request):
    take(request, ("number",), ("agency", "limit", "page"))
    number, (page, limit) = text(request["number"], "number", 60), sizes(request)
    if not AWARD.fullmatch(number):
        raise Problem("Give one award number, such as R01HL105756 or 1755544.")
    tried, filters, covers = spellings(number), [], None
    filters.append("funder_award_id:" + "|".join(tried))
    if request.get("agency"):
        chosen, covers = scope(request)
        filters.append("funder.id:" + "|".join(a["openalex"] for a in chosen))
    found = web.read_json(ALEX + "awards", filter=",".join(filters), per_page=50, select=GRANT)["results"]
    if not found:
        raise Problem("OpenAlex lists no award with this number" + (f" from {covers}" if covers else ".") + " That does not mean "
                      "that there is none. Check the number on the paper, then try the agency's own site with the action portals.")
    official = [a for a in found if not str(a.get("provenance")).endswith(SAID_IN_PAPERS)]
    said = sorted((a for a in found if a not in official), key=lambda a: -(a["funded_outputs_count"] or 0))
    papers = web.read_json(ALEX + "works", filter="awards.id:" + "|".join(last(a["id"]) for a in found), per_page=limit,
                           page=page, select=PAPER)
    return {"spellingsTried": tried, "awardRecords": [grant(a) for a in official],
            "papersAlsoNameItWith": [{**(brief(BY_OPENALEX[last(a["funder"]["id"])]) if last(a["funder"]["id"]) in BY_OPENALEX
                                         else {"name": a["funder"]["display_name"]}),
                                      "number": a["funder_award_id"], "papers": a["funded_outputs_count"]} for a in said[:8]],
            "papers": listing(papers, page, limit, paper),
            "note": "awardRecords come from a funder's own list. papersAlsoNameItWith comes from what papers say, which can name the "
                    "wrong funder or another award with the same number. If awardRecords is empty, the agency is not confirmed."}


def search_papers(request):
    take(request, ("query",), ("agency", "year_from", "year_to", "limit", "page"))
    (page, limit), (chosen, covers) = sizes(request), scope(request)
    filters = ["title_and_abstract.search:" + words(request["query"]), "funders.id:" + "|".join(a["openalex"] for a in chosen),
               *years(request, "publication_year")]
    found = web.read_json(ALEX + "works", filter=",".join(filters), per_page=limit, page=page, select=PAPER)
    return dict(listing(found, page, limit, paper), covers=covers, note=UNKNOWN)


def search_awards(request):
    take(request, ("query",), ("agency", "year_from", "year_to", "limit", "page"))
    (page, limit), (chosen, covers) = sizes(request), scope(request)
    filters = ["funder.id:" + "|".join(a["openalex"] for a in chosen), *years(request, "start_year")]
    found = web.read_json(ALEX + "awards", search=words(request["query"]), filter=",".join(filters), per_page=limit, page=page,
                          select=GRANT)
    return dict(listing(found, page, limit, grant), covers=covers,
                note="An award that matches a topic is a lead. It does not show which papers it paid for.")


if __name__ == "__main__":
    sys.exit(web.main({"check_paper": check_paper, "trace_award": trace_award, "search_papers": search_papers,
                       "search_awards": search_awards, "agencies": agencies, "repositories": repositories, "portals": portals}))
