"""One Finder per institution: DataCite DOIs whose creators or contributors list the institution's
ROR ID. A record without that ID is never reported as a match.

Source: scripts/finders/affiliation.py. Copied into each R1 university Finder by r1/build.py,
beside finder_core.py. https://support.datacite.org/docs/api-queries
"""
import re
import urllib.parse

from finder_core import (DATACITE, DATACITE_FIELDS, WS, FinderError, I, clean, form_encode, get, is_integer, join, length,
                         query_words, repository_options, serve, text_of, trim, truthy, string_of)

_DOI = re.compile(r"10\.[0-9]{4,9}/[^" + WS + r'"<>\\]{1,280}')
_ROR = re.compile(r"(?:https?://ror\.org/)?(0[a-hj-km-np-tv-z0-9]{6}[0-9]{2})", I)


def doi_path(doi):
    """Keep the prefix/suffix slash; escape anything else that could change the request path."""
    return "/".join(urllib.parse.quote(part, safe="-_.!~*'()", errors="strict") for part in doi.split("/"))


def ror_id(value):
    m = _ROR.fullmatch(trim(value)) if isinstance(value, str) else None
    return m.group(1).lower() if m else None


def affiliation_provider(rors, institution, **provider):
    scope = list(dict.fromkeys(ror_id(r) for r in rors))
    if not scope or None in scope:
        raise ValueError("Expected ROR IDs")
    primary = ror_id(rors[0])

    def normalize(rid):
        if not isinstance(rid, str) or length(rid) > 320:
            raise FinderError("invalid")
        doi = re.sub(r"^(?:doi:[" + WS + r"]*|dc:[" + WS + r"]*|https?://(?:dx\.)?doi\.org/)", "", trim(rid),
                     count=1, flags=I)
        if not _DOI.fullmatch(doi):
            raise FinderError("invalid")
        return doi.lower()

    def matched_affiliation(a):
        """The first affiliation on a creator or contributor that carries an in-scope ROR ID."""
        people = [*(a["creators"] if isinstance(a.get("creators"), list) else []),
                  *(a["contributors"] if isinstance(a.get("contributors"), list) else [])]
        for person in people:
            affiliations = get(person, "affiliation")
            for aff in affiliations if isinstance(affiliations, list) else []:
                ror = ror_id(get(aff, "affiliationIdentifier"))
                scheme = get(aff, "affiliationIdentifierScheme")
                if ror and ror in scope and (not truthy(scheme) or re.fullmatch("ror", string_of(scheme), I)):
                    return {"ror": "https://ror.org/" + ror, "name": clean(aff.get("name"), 200) or institution}
        return None

    def verified(item, requested=None):
        a = get(item, "attributes")
        if get(item, "type") != "dois" or get(a, "state") != "findable":
            raise FinderError("unavailable")
        try:
            rid = normalize(get(item, "id"))
            if rid != normalize(get(a, "doi")) or (requested and rid != requested):
                raise FinderError("mismatch")
        except Exception:
            raise FinderError("schema") from None
        title = clean(get(get(get(a, "titles"), 0), "title"), 500)
        if not title:
            raise FinderError("schema")
        affiliation = matched_affiliation(a)
        if not affiliation:
            raise FinderError("unavailable")
        creators = a.get("creators")
        authors = creators if isinstance(creators, list) else []

        def author(c):
            name = get(c, "name")
            return clean(name if truthy(name) else
                         join([v for v in (get(c, "givenName"), get(c, "familyName")) if truthy(v)], " "), 160)
        publisher = a.get("publisher")
        rights = get(a.get("rightsList"), 0)
        year = a.get("publicationYear")
        result = {"id": rid, "doi": rid, "title": title, "url": "https://doi.org/" + rid,
                  "source": "DataCite public DOI metadata only", "institution": institution, "affiliation": affiliation,
                  "metadataUrl": DATACITE + "/dois/" + doi_path(rid),
                  "publisher": clean(publisher if isinstance(publisher, str) else get(publisher, "name"), 200) or None,
                  "resourceType": clean(get(a.get("types"), "resourceTypeGeneral"), 60) or None,
                  "authors": [x for x in (author(c) for c in authors[:40 if requested else 5]) if x],
                  "authorCount": len(authors) if isinstance(creators, list) else None,
                  "published": text_of(year) if is_integer(year) else None,
                  "version": clean(a.get("version"), 48) or None,
                  "license": clean(get(rights, "rights") if truthy(get(rights, "rights")) else get(rights, "rightsUri"),
                                   250) or None}
        if requested:
            descriptions = a.get("descriptions")
            abstract = (next((d for d in descriptions if get(d, "descriptionType") == "Abstract"), None)
                        if isinstance(descriptions, list) else None)
            result["summary"] = clean(get(abstract, "description"), 1500) or None
        return result

    async def search(request_json, query, limit, page):
        words, scoped = query_words(query), [("affiliation-id", primary)]
        if len(scope) > 1:
            # The filter reads one ID. A campus with two official ones names both in the query instead.
            either = " OR ".join('"https://ror.org/' + r + '"' for r in scope)
            words = "(" + words + ") AND (" + " OR ".join(
                role + ".affiliation.affiliationIdentifier:(" + either + ")" for role in ("creators", "contributors")) + ")"
            scoped = []
        params = form_encode([("query", words), *scoped, ("affiliation", "true"), ("page[number]", text_of(page)),
                              ("page[size]", text_of(limit)), ("disable-facets", "true"),
                              ("fields[dois]", DATACITE_FIELDS + ",contributors,types")])
        response = await request_json(DATACITE + "/dois?" + params)
        if not isinstance(get(response, "data"), list):
            raise FinderError("schema")
        # A malformed or contradictory copy must not let its apparently valid
        # neighbor through. Maintain the original page length for omission and
        # pagination accounting; do not silently choose the first/last copy.
        rows = response["data"]
        accepted, disputed = {}, set()
        for row in rows[:int(limit)]:
            claims = set()
            for value in (get(row, "id"), get(get(row, "attributes"), "doi")):
                try:
                    claims.add(normalize(value))
                except FinderError:
                    pass
            try:
                # Compare the fuller citation, not only the five displayed authors.
                result = verified(row, next(iter(claims)) if len(claims) == 1 else None)
            except FinderError:
                disputed.update(claims)
                continue
            rid = result["id"]
            if len(claims) != 1:
                disputed.update(claims)
                continue
            # Compare all provider-reported creator names, including those beyond
            # the display limit, without storing any of the raw records.
            citation = (result, get(get(row, "attributes"), "creators"))
            if rid in accepted:
                if accepted[rid][1] != citation:
                    disputed.add(rid)
            else:
                accepted[rid] = (row, citation)

        def parse(row):
            result = verified(row)
            rid = result["id"]
            if rid in disputed or rid not in accepted or accepted[rid][0] is not row:
                raise FinderError("schema")
            return result

        return {"rows": rows, "parse": parse, "total": get(get(response, "meta"), "total")}

    async def record(request_json, doi):
        response = await request_json(DATACITE + "/dois/" + doi_path(doi) + "?affiliation=true")
        return verified(get(response, "data"), doi)

    search_by = "whose DataCite metadata lists " + institution + " as an author or contributor affiliation, by public keywords"
    return dict(provider, origin=DATACITE, searchBy=search_by, normalize=normalize, search=search, record=record,
                institution=institution, rors=scope)


def serve_affiliation(config):
    serve(repository_options(affiliation_provider(**config)))
