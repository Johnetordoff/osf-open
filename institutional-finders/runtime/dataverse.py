

# Institutional Dataverse Search and Native APIs. Use published versions exclusively.
def normalize(rid):
    if not isinstance(rid, str) or length(rid) > 320:
        raise Failure("invalid")
    pid = re.sub(r"^(?:doi:[" + WS + r"]*|https://doi\.org/)", "", trim(rid), count=1, flags=I)
    if (not re.fullmatch(r"10\.[0-9]{4,9}/[A-Z0-9][A-Z0-9_./-]{1,170}", pid, I)
            or not pid.lower().startswith(provider["prefix"].lower() + "/")
            or any(not p or p in (".", "..") for p in pid.split("/"))):
        raise Failure("invalid")
    return pid


def landing(doi):
    return "https://doi.org/" + doi


def hit(item):
    state = get(item, "versionState")
    if (get(item, "type") != "dataset" or not clean(get(item, "name"), 450) or not clean(get(item, "published_at"), 40)
            or (truthy(state) and state != "RELEASED")):
        raise Failure("schema")
    rid = normalize(get(item, "global_id"))
    authors = get(item, "authors")
    return {"id": rid, "doi": rid, "url": landing(rid), "title": clean(get(item, "name"), 450),
            "published": clean(get(item, "published_at"), 40) or None,
            "authors": [clean(x, 160) for x in authors[:8]] if isinstance(authors, list) else [],
            "authorCount": len(authors) if isinstance(authors, list) else None,
            "fileCount": count(get(item, "fileCount"))}


def search(query, limit, page):
    params = form_encode([("q", query), ("type", "dataset"), ("fq", "publicationStatus:Published"),
                          ("per_page", text_of(limit)), ("start", text_of((page - 1) * limit)),
                          ("show_relevance", "false"), ("show_facets", "false")])
    body = request_json(provider["origin"] + "/api/search?" + params)
    items = get(get(body, "data"), "items")
    if get(body, "status") != "OK" or not isinstance(items, list) or len(items) > limit:
        raise Failure("schema")
    return {"rows": items, "total": get(body["data"], "total_count"), "parse": hit}


def either(*values):
    """The || chain: the first truthy value, else the last."""
    return next((v for v in values[:-1] if truthy(v)), values[-1])


def record(rid):
    pid = normalize(rid)
    body = request_json(provider["origin"] + "/api/datasets/:persistentId/versions/:latest-published?"
                        + form_encode([("persistentId", "doi:" + pid)]))
    d = get(body, "data")
    major, minor = get(d, "versionNumber"), get(d, "versionMinorNumber")
    if (get(body, "status") != "OK" or get(d, "versionState") != "RELEASED" or not is_safe_integer(major)
            or not is_safe_integer(minor) or major < 1 or minor < 0):
        raise Failure("unavailable")
    doi = normalize(get(d, "datasetPersistentId"))
    if doi.lower() != pid.lower():
        raise Failure("schema")
    fields = get(get(get(d, "metadataBlocks"), "citation"), "fields")
    if not isinstance(fields, list):
        raise Failure("schema")

    def field(k):
        return get(next((x for x in fields if get(x, "typeName") == k), None), "value")
    title = clean(field("title"), 450)
    if not title:
        raise Failure("schema")
    reported = field("author")
    authors = reported if isinstance(reported, list) else []
    files = d["files"] if isinstance(get(d, "files"), list) else None
    restrictions = None if files is None else [
        get(f, "restricted") if isinstance(get(f, "restricted"), bool) else get(get(f, "dataFile"), "restricted")
        for f in files]
    lic = get(d, "license")
    return {"id": doi, "doi": doi, "url": landing(doi), "title": title,
            "authors": [x for x in (clean(get(get(a, "authorName"), "value"), 160) for a in authors[:30]) if x],
            "authorCount": len(authors) if isinstance(reported, list) else None,
            "version": text_of(major) + "." + text_of(minor),
            "published": clean(get(d, "releaseTime"), 40) or None,
            "license": clean(either(get(lic, "name"), get(lic, "uri"), lic if isinstance(lic, str) else None), 200) or None,
            "terms": clean(get(d, "termsOfUse"), 350) or None,
            "summary": clean(get(get(get(field("dsDescription"), 0), "dsDescriptionValue"), "value"), 1400) or None,
            "fileCount": len(files) if files is not None else None,
            "restrictedFileCount": (sum(1 for x in restrictions if x) if restrictions is not None
                                    and all(isinstance(x, bool) for x in restrictions) else None)}
