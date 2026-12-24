"""U.S. research: works in OpenAlex with an author at a U.S. institution and an open copy in a repository.

https://developers.openalex.org/api-reference/works
"""
import re

from finder_core import FinderError, I, clean, form_encode, get, text_of, trim
from lookup import returned_id

ORIGIN = "https://api.openalex.org"
SCOPE = "authorships.institutions.country_code:US,open_access.any_repository_has_fulltext:true"
FIELDS = "id,doi,display_name,type,publication_date,authorships,locations"


def normalize(rid):
    found = re.fullmatch(r"(?:https://openalex\.org/)?(W[1-9][0-9]{0,19})", trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1).upper()


def listed(value):
    return value if isinstance(value, list) else []


def names(values, size):
    return list(dict.fromkeys(n for n in (clean(v, 200) for v in values) if n))[:size]


def work(row, detail=False):
    rid, title = returned_id(normalize, get(row, "id")), clean(get(row, "display_name"), 500)
    authors, size = listed(get(row, "authorships")), 40 if detail else 5
    schools = names([get(i, "display_name") for a in authors for i in listed(get(a, "institutions"))
                     if get(i, "country_code") == "US"], size)
    held = names([get(get(p, "source"), "display_name") for p in listed(get(row, "locations"))  # PubMed lists, but holds no copy.
                  if get(p, "is_oa") is True and get(get(p, "source"), "type") == "repository"], size)
    if not schools or not held:  # The filter asked for both.
        raise FinderError("unavailable")
    if not title:
        raise FinderError("schema")
    doi = re.fullmatch(r"https://doi\.org/(10\.[0-9]{4,9}/[^\s<>\"]{1,280})", get(row, "doi") or "")
    return {"id": rid, "title": title, "url": "https://doi.org/" + doi.group(1) if doi else "https://openalex.org/" + rid,
            "source": "OpenAlex", "doi": doi.group(1) if doi else None, "type": clean(get(row, "type"), 60) or None,
            "published": clean(get(row, "publication_date"), 10) or None,
            "authors": names([get(get(a, "author"), "display_name") for a in authors], size), "authorCount": len(authors) or None,
            "usInstitutions": schools, "repositories": held}


async def search(request_json, query, limit, page):
    data = await request_json(ORIGIN + "/works?" + form_encode([
        ("search", query), ("filter", SCOPE), ("per_page", text_of(limit)), ("page", text_of(page)), ("select", FIELDS)]))
    return {"rows": get(data, "results"), "parse": work, "total": get(get(data, "meta"), "count")}


async def record(request_json, rid):
    found = work(await request_json(ORIGIN + "/works/" + rid + "?select=" + FIELDS), True)
    if found["id"] != rid:
        raise FinderError("schema")
    return found


PROVIDER = {
    "key": "us_research", "name": "U.S. research", "origin": ORIGIN,
    "searchBy": "with an author at a U.S. institution and an open copy in a repository",
    "idHelp": "Use the DOI, or the OpenAlex ID that a search returned, such as W2302501749.",
    "normalize": normalize, "search": search, "record": record,
}
