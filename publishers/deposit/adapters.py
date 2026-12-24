"""One adapter per repository platform. Each follows the platform's published deposit API.

Dataverse   https://guides.dataverse.org/en/latest/api/native-api.html
InvenioRDM  https://inveniordm.docs.cern.ch/reference/rest_api_index/ (also Zenodo)
Figshare    https://docs.figshare.com/ (version 2)
Dryad       https://github.com/datadryad/dryad-app/blob/main/documentation/apis/submission.md

An adapter builds the payload, writes one private draft and reads it back. `submit` runs once, only
for the session that holds a matching approval. Nothing here retries, deletes or edits a public record.
"""
import json
import re
import secrets
from urllib.parse import quote, urlencode, urlsplit

from . import packet as pk
from .transport import CHUNK, Rejected, Transport, Uncertain, Unavailable

DATAVERSE_SUBJECTS = frozenset((
    "Agricultural Sciences", "Arts and Humanities", "Astronomy and Astrophysics", "Business and Management",
    "Chemistry", "Computer and Information Science", "Earth and Environmental Sciences", "Engineering", "Law",
    "Mathematical Sciences", "Medicine, Health and Life Sciences", "Physics", "Social Sciences", "Other"))


def names(packet):
    return [", ".join(filter(None, (c["family"].strip(), (c.get("given") or "").strip()))) for c in packet["creators"]]


def _safe(value):
    return quote(str(value), safe="")


def _dict(value):
    if not isinstance(value, dict):
        raise Unavailable("reply_invalid")
    return value


def _list(value):
    if not isinstance(value, list):
        raise Unavailable("reply_invalid")
    return value


def _body(handle, size, before=b"", after=b""):
    """Stream a file of an exact size. A file that changed on disk stops the upload."""
    if before:
        yield before
    left = size
    while left:
        block = handle.read(min(CHUNK, left))
        if not block:
            raise Uncertain("file_changed")
        left -= len(block)
        yield block
    if after:
        yield after


class Adapter:
    platform = ""
    actions = ("publish",)
    upload_domain = None
    id_pattern = r"[0-9]{1,18}"

    def __init__(self, origin, token, options=None, opener=None):
        self.options = options or {}
        self.http = Transport(origin, token, self.auth, self.upload_domain, opener)
        self.origin = origin

    @staticmethod
    def auth(token):
        return "Authorization", "Bearer " + token

    def created(self, build):
        """The create request went through. An unreadable reply leaves an unknown draft behind."""
        try:
            ident = str(build())
        except (KeyError, TypeError, IndexError, Unavailable):
            raise Uncertain("reply_invalid") from None
        return self.check_id(ident, Uncertain)

    @classmethod
    def check_id(cls, ident, error=Rejected):
        if not re.fullmatch(cls.id_pattern, str(ident)):
            raise error("draft_id_invalid")
        return str(ident)

    @classmethod
    def problems(cls, packet, options, files):
        return []

    def finish(self, packet, draft, files):
        """Optional settings that need the uploaded files, such as an embargo."""

    def candidates(self, title):
        """Drafts that an unanswered create request may have left. None means the platform has no such lookup."""
        return None


def observed(**fields):
    """A provider's own account of a draft. None means the provider did not report the value."""
    base = dict(state="unknown", title=None, creators=None, license=None, visibility=None, embargo_until=None,
                files=[], url=None, public_url=None, doi=None)
    base.update(fields)
    return base


class Dataverse(Adapter):
    platform = "dataverse"
    actions = ("review", "publish")

    @staticmethod
    def auth(token):
        return "X-Dataverse-key", token

    @classmethod
    def problems(cls, packet, options, files):
        out = []
        if not options.get("collection"):
            out.append(("missing", "options.collection"))
        if not packet.get("contact"):
            out.append(("missing", "contact"))
        subjects = packet.get("subjects") or []
        if not subjects:
            out.append(("missing", "subjects"))
        elif not set(subjects) <= DATAVERSE_SUBJECTS:
            out.append(("dataverse_subject", "subjects"))
        for f in files:
            if set(f["name"]) & set('/:*?"<>|;#'):
                out.append(("file_characters", f["name"]))
            if f["name"].lower().endswith((".zip", ".gz", ".tgz")):
                out.append(("dataverse_archive", f["name"]))
        return out

    @staticmethod
    def payload(packet, options):
        def field(name, value, multiple=False):
            return {"typeName": name, "typeClass": "primitive", "multiple": multiple, "value": value}

        def compound(name, rows):
            return {"typeName": name, "typeClass": "compound", "multiple": True,
                    "value": [{k: field(k, v) for k, v in row.items() if v} for row in rows]}
        creators = []
        for person, name in zip(packet["creators"], names(packet)):
            row = {"authorName": name, "authorAffiliation": person.get("affiliation")}
            row = {k: field(k, v) for k, v in row.items() if v}
            if person.get("orcid"):
                row["authorIdentifierScheme"] = {**field("authorIdentifierScheme", "ORCID"),
                                                 "typeClass": "controlledVocabulary"}
                row["authorIdentifier"] = field("authorIdentifier", pk.orcid(person["orcid"]))
            creators.append(row)
        fields = [field("title", packet["title"]),
                  {"typeName": "author", "typeClass": "compound", "multiple": True, "value": creators},
                  compound("datasetContact", [{"datasetContactName": packet["contact"]["name"],
                                               "datasetContactEmail": packet["contact"]["email"]}]),
                  compound("dsDescription", [{"dsDescriptionValue": packet["description"]}]),
                  {"typeName": "subject", "typeClass": "controlledVocabulary", "multiple": True,
                   "value": packet["subjects"]}]
        if packet.get("keywords"):
            fields.append(compound("keyword", [{"keywordValue": k} for k in packet["keywords"]]))
        version = {"metadataBlocks": {"citation": {"displayName": "Citation Metadata", "fields": fields}},
                   "license": packet["license"]}
        if packet["visibility"] == "restricted":
            version["fileAccessRequest"] = True
        return {"datasetVersion": version}

    def _data(self, reply):
        reply = _dict(reply)
        if reply.get("status") != "OK":
            raise Unavailable("reply_invalid")
        return reply.get("data")

    def preflight(self, packet):
        me = _dict(self._data(self.http.get("/api/users/:me")))
        wanted = pk.LICENSES[packet["license"]]
        for row in _list(self._data(self.http.get("/api/licenses"))):
            if isinstance(row, dict) and row.get("active", True) and pk.license_key(row.get("uri")) == wanted:
                self._license = {"name": row.get("name"), "uri": row.get("uri")}
                break
        else:
            raise Rejected("license_unavailable")
        _dict(self._data(self.http.get("/api/dataverses/" + _safe(self.options["collection"]))))
        return me.get("identifier") or me.get("displayName")

    def create(self, packet):
        body = self.payload(packet, self.options)
        body["datasetVersion"]["license"] = self._license
        reply = self.http.send("POST", f"/api/dataverses/{_safe(self.options['collection'])}/datasets", body)[2]
        return self.created(lambda: self._data(reply)["id"])

    def upload(self, draft, row, handle, packet):
        # Keep the original bytes: no tabular conversion.
        info = json.dumps({"restrict": "true" if packet["visibility"] == "restricted" else "false", "tabIngest": "false"})
        mark = "----osfpublisher" + secrets.token_hex(16)
        name = row["name"].encode()
        before = (f'--{mark}\r\nContent-Disposition: form-data; name="jsonData"\r\n\r\n{info}\r\n'
                  f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="').encode() + name + (
                  b'"\r\nContent-Type: application/octet-stream\r\n\r\n')
        after = f"\r\n--{mark}--\r\n".encode()
        self.http.send("POST", f"/api/datasets/{draft}/add", _body(handle, row["size"], before, after),
                       "multipart/form-data; boundary=" + mark, len(before) + row["size"] + len(after))

    def finish(self, packet, draft, files):
        if packet["visibility"] != "embargoed":
            return
        version = _dict(self._data(self.http.get(f"/api/datasets/{draft}/versions/:draft?excludeFiles=false")))
        ids = [_dict(_dict(f).get("dataFile")).get("id") for f in _list(version.get("files"))]
        if not ids or any(type(i) is not int for i in ids):
            raise Unavailable("reply_invalid")
        self.http.send("POST", f"/api/datasets/{draft}/files/actions/:set-embargo",
                       {"dateAvailable": packet["embargo_until"], "reason": packet.get("embargo_reason", ""),
                        "fileIds": ids})

    def read(self, draft):
        version = _dict(_dict(self._data(self.http.get(f"/api/datasets/{draft}"))).get("latestVersion"))
        locks = _list(self._data(self.http.get(f"/api/datasets/{draft}/locks")))
        kinds = {_dict(x).get("lockType") for x in locks}
        state = {"RELEASED": "published", "DRAFT": "draft"}.get(version.get("versionState"), "unknown")
        if state == "draft" and "InReview" in kinds:
            state = "in_review"
        elif state == "draft" and kinds & {"finalizePublication", "Workflow"}:
            state = "processing"
        block = _dict(_dict(version.get("metadataBlocks")).get("citation"))
        fields = {_dict(f).get("typeName"): f.get("value") for f in _list(block.get("fields"))}
        creators = [_dict(_dict(a).get("authorName")).get("value") for a in _list(fields.get("author") or [])]
        files, until, restricted = [], set(), set()
        for f in _list(version.get("files") or []):
            data = _dict(_dict(f).get("dataFile"))
            check = data.get("checksum") if isinstance(data.get("checksum"), dict) else {}
            kind = str(check.get("type", "")).replace("-", "").lower()
            files.append({"name": f.get("label") or data.get("filename"), "size": data.get("filesize"),
                          "md5": check.get("value") if kind == "md5" else data.get("md5"),
                          "sha256": check.get("value") if kind == "sha256" else None})
            restricted.add(f.get("restricted") is True)
            until.add((data.get("embargo") or {}).get("dateAvailable"))
        visibility = None
        if len(restricted) == 1 and len(until) == 1:
            visibility = "embargoed" if until != {None} else "restricted" if restricted == {True} else "public"
        pid = version.get("datasetPersistentId")
        pid = pid if isinstance(pid, str) and len(pid) < 200 else None
        page = self.origin + "/dataset.xhtml?persistentId=" + quote(pid, safe="") if pid else None
        return observed(state=state, title=fields.get("title"), creators=creators,
                        license=pk.license_key((version.get("license") or {}).get("uri")) or None,
                        visibility=visibility, embargo_until=next(iter(until)) if len(until) == 1 else None,
                        files=files, url=page, public_url=page if state == "published" else None,
                        doi=pid[4:] if pid and pid.startswith("doi:") else None)

    def submit(self, draft, action, packet):
        path = "submitForReview" if action == "review" else "actions/:publish?type=major"
        self.http.send("POST", f"/api/datasets/{draft}/{path}")

    def candidates(self, title):
        query = urlencode([("role_ids", n) for n in range(1, 9)] + [
            ("dvobject_types", "Dataset"), ("published_states", "Draft"), ("published_states", "Unpublished"),
            ("mydata_search_term", '"' + title.replace('"', " ") + '"'), ("per_page", "10")])
        reply = _dict(self.http.get("/api/mydata/retrieve?" + query))
        if reply.get("success") is False:
            return []
        return [str(r["entity_id"]) for r in _list(_dict(reply.get("data")).get("items"))
                if isinstance(r, dict) and r.get("name") == title and "entity_id" in r]


class InvenioRDM(Adapter):
    platform = "inveniordm"
    actions = ("review", "publish")
    id_pattern = r"[a-z0-9]{1,12}(?:-[a-z0-9]{1,12}){0,3}"
    KINDS = {"article": "publication-article", "preprint": "publication-preprint", "dataset": "dataset",
             "software": "software", "thesis": "publication-thesis", "other": "other"}

    @classmethod
    def problems(cls, packet, options, files):
        out = []
        if not options.get("publisher"):
            out.append(("missing", "options.publisher"))
        if not packet.get("publication_date"):
            out.append(("missing", "publication_date"))
        return out

    @classmethod
    def payload(cls, packet, options):
        creators = []
        for c in packet["creators"]:
            person = {"type": "personal", "family_name": c["family"], "given_name": c.get("given") or ""}
            if c.get("orcid"):
                person["identifiers"] = [{"scheme": "orcid", "identifier": pk.orcid(c["orcid"])}]
            creators.append({"person_or_org": person,
                             **({"affiliations": [{"name": c["affiliation"]}]} if c.get("affiliation") else {})})
        meta = {"title": packet["title"], "creators": creators, "description": packet["description"],
                "publication_date": packet["publication_date"], "publisher": options["publisher"],
                "resource_type": {"id": options.get("resource_type") or cls.KINDS[packet["kind"]]},
                "rights": [{"id": packet["license"].lower()}]}
        words = [*packet.get("keywords", []), *packet.get("subjects", [])]
        if words:
            meta["subjects"] = [{"subject": w} for w in words]
        if packet.get("related"):
            meta["related_identifiers"] = [{"identifier": d, "scheme": "doi", "relation_type": {"id": "references"}}
                                           for d in packet["related"]]
        access = {"record": "public", "files": "public" if packet["visibility"] == "public" else "restricted"}
        if packet["visibility"] == "embargoed":
            access["embargo"] = {"active": True, "until": packet["embargo_until"],
                                 "reason": packet.get("embargo_reason", "")}
        return {"access": access, "files": {"enabled": True}, "metadata": meta}

    def preflight(self, packet):
        _dict(_dict(self.http.get("/api/user/records?size=1")).get("hits"))
        return None

    def create(self, packet):
        reply = self.http.send("POST", "/api/records", self.payload(packet, self.options))[2]
        return self.created(lambda: reply["id"])

    def upload(self, draft, row, handle, packet):
        base = f"/api/records/{draft}/draft/files"
        self.http.send("POST", base, [{"key": row["name"]}])
        path = base + "/" + _safe(row["name"])
        self.http.send("PUT", path + "/content", _body(handle, row["size"]), "application/octet-stream", row["size"])
        self.http.send("POST", path + "/commit")

    def read(self, draft):
        try:
            record = _dict(self.http.get(f"/api/records/{draft}/draft"))
            prefix = f"/api/records/{draft}/draft"
        except Unavailable as error:
            if error.params.get("status") != 404:
                raise
            # A published record without later edits has no draft.
            record, prefix = _dict(self.http.get(f"/api/records/{draft}")), f"/api/records/{draft}"
        if str(record.get("id")) != draft:
            raise Unavailable("reply_invalid")
        state = {"in_review": "in_review", "submitted": "in_review", "declined": "draft", "expired": "draft"}.get(
            record.get("status"), "published" if record.get("is_published") is True else "draft")
        listing = _dict(self.http.get(prefix + "/files"))
        files = []
        for f in _list(listing.get("entries") or []):
            done = _dict(f).get("status", "completed") == "completed"
            check = str(f.get("checksum") or "") if done else ""
            files.append({"name": f.get("key"), "size": f.get("size") if done else None,
                          "md5": check.removeprefix("md5:") if check.startswith("md5:") else None, "sha256": None,
                          "complete": done})
        meta, access = _dict(record.get("metadata")), _dict(record.get("access"))
        embargo = access.get("embargo") or {}
        visibility = ("embargoed" if embargo.get("active") else
                      {"public": "public", "restricted": "restricted"}.get(access.get("files")))
        creators = []
        for c in _list(meta.get("creators") or []):
            person = _dict(_dict(c).get("person_or_org"))
            creators.append(", ".join(filter(None, (person.get("family_name"), person.get("given_name"))))
                            or person.get("name"))
        rights = [str(_dict(r).get("id") or "").lower() for r in _list(meta.get("rights") or [])]
        known = {k.lower(): v for k, v in pk.LICENSES.items()}
        doi = ((record.get("pids") or {}).get("doi") or {}).get("identifier")
        page = self.origin + ("/records/" if state == "published" else "/uploads/") + draft
        return observed(state=state, title=meta.get("title"), creators=creators,
                        license=known.get(rights[0], rights[0]) if len(rights) == 1 else None,
                        visibility=visibility, embargo_until=embargo.get("until") if embargo.get("active") else None,
                        files=files, url=page, public_url=page if state == "published" else None, doi=doi)

    def submit(self, draft, action, packet):
        if action == "review":
            if not self.options.get("community"):
                raise Rejected("community_missing")
            self.http.send("PUT", f"/api/records/{draft}/draft/review",
                           {"receiver": {"community": self.options["community"]}, "type": "community-submission"})
        self.http.send("POST", f"/api/records/{draft}/draft/actions/" + (
            "submit-review" if action == "review" else "publish"))

    def candidates(self, title):
        query = urlencode({"q": 'metadata.title:"' + title.replace("\\", " ").replace('"', " ") + '"', "size": "10",
                           "sort": "newest"})
        hits = _list(_dict(_dict(self.http.get("/api/user/records?" + query)).get("hits")).get("hits"))
        return [str(h["id"]) for h in hits if isinstance(h, dict) and (h.get("metadata") or {}).get("title") == title]


class Figshare(Adapter):
    platform = "figshare"
    upload_domain = "figshare.com"
    KINDS = {"article": "journal contribution", "preprint": "preprint", "dataset": "dataset",
             "software": "software", "thesis": "thesis", "other": "online resource"}

    @staticmethod
    def auth(token):
        return "Authorization", "token " + token

    @classmethod
    def problems(cls, packet, options, files):
        out = []
        if packet.get("visibility") == "restricted":
            out.append(("restricted_unsupported", "visibility"))
        if not packet.get("keywords"):
            out.append(("missing", "keywords"))
        if not options.get("categories"):
            out.append(("missing", "options.categories"))
        return out

    @classmethod
    def payload(cls, packet, options):
        authors = []
        for c in packet["creators"]:
            row = {"name": " ".join(filter(None, (c.get("given"), c["family"])))}
            if c.get("orcid"):
                row["orcid_id"] = pk.orcid(c["orcid"])
            authors.append(row)
        body = {"title": packet["title"], "description": packet["description"], "authors": authors,
                "keywords": packet["keywords"], "categories": options["categories"],
                "defined_type": options.get("resource_type") or cls.KINDS[packet["kind"]],
                "license": packet["license"]}
        if packet.get("related"):
            body["references"] = ["https://doi.org/" + d for d in packet["related"]]
        return body

    def preflight(self, packet):
        me = _dict(self.http.get("/v2/account"))
        wanted = pk.LICENSES[packet["license"]]
        for row in _list(self.http.get("/v2/account/licenses")):
            if (isinstance(row, dict) and type(row.get("value")) is int
                    and pk.license_key(row.get("url")) == wanted):
                self._license = row["value"]
                return str(me["id"]) if type(me.get("id")) is int else None
        raise Rejected("license_unavailable")

    def create(self, packet):
        body = {**self.payload(packet, self.options), "license": self._license}
        reply = self.http.send("POST", "/v2/account/articles", body)[2]
        return self.created(lambda: reply.get("entity_id") or reply["location"].rstrip("/").rsplit("/", 1)[1])

    def upload(self, draft, row, handle, packet):
        base = f"/v2/account/articles/{draft}/files"
        reply = self.http.send("POST", base, {"name": row["name"], "size": row["size"], "md5": row["md5"]})[2]
        location = reply.get("location") if isinstance(reply, dict) else None
        ident = str(location or "").rstrip("/").rsplit("/", 1)[-1]
        if not ident.isdigit():
            raise Uncertain("reply_invalid")
        target = _dict(self.http.get(base + "/" + ident)).get("upload_url")
        if (not isinstance(target, str) or urlsplit(target).query
                or not urlsplit(target).netloc.endswith("." + self.upload_domain)):
            raise Uncertain("url_refused")
        parts = sorted(_list(_dict(self.http.get(target)).get("parts")), key=lambda p: _dict(p).get("startOffset", -1))
        at = 0
        for part in parts:
            number, start, end = part.get("partNo"), part.get("startOffset"), part.get("endOffset")
            if not all(type(v) is int for v in (number, start, end)) or start != at or not start <= end < row["size"]:
                raise Uncertain("reply_invalid")
            self.http.send("PUT", f"{target}/{number}", _body(handle, end - start + 1), "application/octet-stream",
                           end - start + 1)
            at = end + 1
        if at != row["size"]:
            raise Uncertain("reply_invalid")
        self.http.send("POST", base + "/" + ident)

    def finish(self, packet, draft, files):
        if packet["visibility"] == "embargoed":
            self.http.send("PUT", f"/v2/account/articles/{draft}/embargo", {
                "is_embargoed": True, "embargo_type": "file", "embargo_date": packet["embargo_until"],
                "embargo_title": "", "embargo_reason": packet.get("embargo_reason", ""), "embargo_options": []})

    def read(self, draft):
        record = _dict(self.http.get(f"/v2/account/articles/{draft}"))
        if str(record.get("id")) != draft:
            raise Unavailable("reply_invalid")
        files = []
        for page in range(1, 12):
            rows = _list(self.http.get(f"/v2/account/articles/{draft}/files?page={page}&page_size=100"))
            for f in rows:
                done = str(_dict(f).get("status", "available")).lower() in ("available", "completed", "")
                files.append({"name": f.get("name"), "size": f.get("size"), "md5": f.get("computed_md5") or None,
                              "sha256": None, "complete": done})
            if len(rows) < 100:
                break
        review = str(record.get("curation_status") or "").lower()
        state = ("published" if record.get("is_public") is True or record.get("status") == "public" else
                 "in_review" if review in ("pending", "in_review", "under review", "review") else "draft")
        embargo = record.get("is_embargoed") is True
        public = record.get("url_public_html") if state == "published" else None
        return observed(state=state, title=record.get("title"),
                        creators=[_dict(a).get("full_name") for a in _list(record.get("authors") or [])],
                        license=pk.license_key((record.get("license") or {}).get("url")) or None,
                        visibility="embargoed" if embargo else "public",
                        embargo_until=str(record.get("embargo_date") or "")[:10] or None if embargo else None, files=files,
                        url=record.get("url_private_html"), public_url=public, doi=record.get("doi") or None)

    def submit(self, draft, action, packet):
        self.http.send("POST", f"/v2/account/articles/{draft}/publish")

    def candidates(self, title):
        rows = _list(self.http.get("/v2/account/articles?page=1&page_size=100&order=created_date&order_direction=desc"))
        return [str(r["id"]) for r in rows if isinstance(r, dict) and r.get("title") == title and "id" in r]


class Dryad(Adapter):
    platform = "dryad"
    actions = ("review",)
    id_pattern = r"doi:10\.[0-9]{4,9}/[A-Za-z0-9._/-]{1,80}"

    @classmethod
    def problems(cls, packet, options, files):
        out = []
        if packet.get("license") != "CC0-1.0":
            out.append(("dryad_license", "license"))
        if packet.get("visibility") != "public":
            out.append(("dryad_visibility", "visibility"))
        if packet.get("kind") != "dataset":
            out.append(("dryad_kind", "kind"))
        if len(packet.get("keywords") or []) < 3:
            out.append(("dryad_keywords", "keywords"))
        for key in ("field_of_science", "funders"):
            if not options.get(key):
                out.append(("missing", "options." + key))
        for n, c in enumerate(packet.get("creators") or [], 1):
            if isinstance(c, dict) and not all(c.get(k) for k in ("family", "given", "email", "affiliation", "orcid")):
                out.append(("dryad_author", f"creators[{n}]"))
        return out

    @staticmethod
    def payload(packet, options):
        body = {"title": packet["title"], "abstract": packet["description"], "keywords": packet["keywords"],
                "fieldOfScience": options["field_of_science"],
                "funders": [{"organization": f} for f in options["funders"]],
                "authors": [{"firstName": c["given"], "lastName": c["family"], "email": c["email"],
                             "affiliation": c["affiliation"], "orcid": pk.orcid(c["orcid"])} for c in packet["creators"]]}
        if packet.get("related"):
            body["relatedWorks"] = [{"relationship": "undefined", "identifierType": "DOI", "identifier": d}
                                    for d in packet["related"]]
        return body

    def _path(self, draft):
        return "/api/v2/datasets/" + _safe(draft)

    def preflight(self, packet):
        user = _dict(self.http.get("/api/v2/test")).get("user_id")
        return str(user) if type(user) is int else None

    def create(self, packet):
        reply = self.http.send("POST", "/api/v2/datasets", self.payload(packet, self.options))[2]
        return self.created(lambda: reply["identifier"])

    def upload(self, draft, row, handle, packet):
        self.http.send("PUT", f"{self._path(draft)}/files/{_safe(row['name'])}", _body(handle, row["size"]),
                       "application/octet-stream", row["size"])

    def read(self, draft):
        record = _dict(self.http.get(self._path(draft)))
        if record.get("identifier") != draft:
            raise Unavailable("reply_invalid")
        link = _dict(_dict(record.get("_links")).get("stash:version")).get("href")
        if not isinstance(link, str) or not re.fullmatch(r"/api/v2/versions/[0-9]{1,18}", link):
            raise Unavailable("reply_invalid")
        files = []
        for page in range(1, 12):
            reply = _dict(self.http.get(f"{link}/files?page={page}&per_page=100"))
            rows = _list(_dict(reply.get("_embedded") or {}).get("stash:files") or [])
            for f in rows:
                kind = str(_dict(f).get("digestType") or "").replace("-", "").lower()
                files.append({"name": f.get("path"), "size": f.get("size"), "md5": f.get("digest") if kind == "md5" else None,
                              "sha256": f.get("digest") if kind == "sha256" else None})
            if len(rows) < 100:
                break
        version, curation = record.get("versionStatus"), str(record.get("curationStatus") or "").lower().replace(" ", "_")
        state = ("published" if curation in ("published", "embargoed") else
                 "processing" if version == "processing" else "in_review" if version == "submitted" else
                 "draft" if version == "in_progress" else "unknown")
        creators = [", ".join(filter(None, (_dict(a).get("lastName"), a.get("firstName"))))
                    for a in _list(record.get("authors") or [])]
        return observed(state=state, title=record.get("title"), creators=creators,
                        license=pk.license_key(record["license"]) if record.get("license") else None,
                        visibility="public", files=files, url=self.origin + "/dashboard",
                        public_url="https://doi.org/" + draft[4:] if state == "published" else None, doi=draft[4:])

    def submit(self, draft, action, packet):
        body = json.dumps([{"op": "replace", "path": "/versionStatus", "value": "submitted"}]).encode()
        self.http.send("PATCH", self._path(draft), body, "application/json-patch+json")


ADAPTERS = {a.platform: a for a in (Dataverse, InvenioRDM, Figshare, Dryad)}
