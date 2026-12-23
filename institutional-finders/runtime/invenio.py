

# Institution-scoped InvenioRDM public records. No file or draft endpoints.
def normalize(rid):
    if not isinstance(rid, str) or not re.fullmatch("[a-z0-9]{5}-[a-z0-9]{5}", rid, I):
        raise Failure("invalid")
    return rid.lower()


def invenio_record(row):
    rid = normalize(get(row, "id"))
    m = get(row, "metadata")
    access = get(row, "access")
    if not truthy(m) or get(row, "is_published") is not True or get(access, "record") != "public" or not clean(get(m, "title"), 450):
        raise Failure("unavailable")
    doi = get(get(get(row, "pids"), "doi"), "identifier")
    if (not isinstance(doi, str) or length(doi) > 200 or not doi.lower().startswith(provider["prefix"].lower() + "/")
            or not re.fullmatch(r"10\.[0-9]{4,9}/[A-Z0-9][A-Z0-9._/-]+", doi, I)
            or any(not p or p in (".", "..") for p in doi.split("/"))):
        raise Failure("schema")
    creators = get(m, "creators")
    names = creators if isinstance(creators, list) else []

    def creator(x):
        person = get(x, "person_or_org")
        return clean(get(person, "name"), 160) or " ".join(
            v for v in (clean(get(person, "given_name"), 80), clean(get(person, "family_name"), 80)) if v)
    rights = get(m, "rights")
    files = get(access, "files")
    return {"id": rid, "doi": doi, "url": provider["origin"] + "/records/" + rid, "title": clean(get(m, "title"), 450),
            "published": clean(get(m, "publication_date"), 40) or None,
            "version": clean(get(m, "version"), 80) or None,
            "authors": [x for x in (creator(c) for c in names[:30]) if x],
            "authorCount": len(names) if isinstance(creators, list) else None,
            "licenses": [x for x in (clean(get(r, "id"), 100) for r in rights[:10]) if x] if isinstance(rights, list) else [],
            "fileAccess": ("embargoed" if get(get(access, "embargo"), "active") is True else "public" if files == "public"
                           else "restricted" if files == "restricted" else "unknown")}


def search(query, limit, page):
    data = request_json(provider["origin"] + "/api/records?"
                        + form_encode([("q", query), ("size", text_of(limit)), ("page", text_of(page))]))
    hits = get(get(data, "hits"), "hits")
    if not isinstance(hits, list) or len(hits) > limit:
        raise Failure("schema")
    total = data["hits"].get("total")
    return {"rows": hits, "parse": invenio_record, "total": first(get(total, "value"), total),
            "exact": is_number(total) or get(total, "relation") == "eq"}


def record(given):
    rid = normalize(given)
    row = invenio_record(request_json(provider["origin"] + "/api/records/" + rid))
    if row["id"] != rid:
        raise Failure("schema")
    return row
