"""OSF JSON:API records, targeted navigation and verified file operations."""
import gzip
import hashlib
import http.client
import io
import re
import tempfile
import zlib
from contextlib import contextmanager
from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlsplit

from .exceptions import (FolderExistsException, HTTPError, IntegrityError,
                         OSFException, PolicyError, TransportError)
from .session import OSFSession
from .utils import norm_remote_path


_UNSAFE_VIEW_URL = re.compile(r"[\x00-\x20\\\x7f]")
_UNSAFE_SEGMENT = re.compile(r"[/\\\x00-\x1f\x7f]")


class IndeterminateWrite(OSFException):
    """The server may have changed. Never retry automatically."""


def _identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value):
        raise ValueError("Invalid OSF identifier.")
    return value


def _mapping(value):
    if not isinstance(value, dict):
        raise IntegrityError("Expected a JSON object.")
    return value


def _link(value):
    if isinstance(value, dict):
        value = value.get("href")
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise IntegrityError("Invalid resource link.")
    return value


def _related(row, name="files"):
    relation = _mapping(_mapping(row.get("relationships", {})).get(name, {}))
    return _link(_mapping(relation.get("links", {})).get("related"))


def _segment(value):
    if (not isinstance(value, str) or value in ("", ".", "..")
            or _UNSAFE_SEGMENT.search(value)):
        raise ValueError("Unsafe or ambiguous path segment.")
    return value


def _close(response):
    close = getattr(response, "close", None)
    if close:
        close()


def _expect(response, status, operation="GET"):
    if response.status_code != status:
        raise HTTPError(f"{operation} returned HTTP {response.status_code}.",
                        status=response.status_code, operation=operation)


class OSFCore:
    def __init__(self, json, session=None):
        self.session = session if session is not None else OSFSession()
        self._generation = getattr(self.session, "generation", None)
        self.data = _mapping(json)
        self.id = self.data.get("id")
        self.attributes = _mapping(json.get("attributes", {}))
        self._links = _mapping(json.get("links", {}))
        self._endpoint = _link(self._links.get("self"))

    def _check_session(self):
        if getattr(self.session, "generation", None) != self._generation:
            raise PolicyError("Session identity changed. Resolve the project again.")

    def _build_url(self, *parts):
        return self.session.build_url(*parts)

    def _get(self, url, **kwargs):
        if not url:
            raise IntegrityError("The server did not provide a required read link.")
        return self.session.get(url, **kwargs)

    def _document(self, url):
        response = self._get(url)
        try:
            _expect(response, 200)
            try:
                doc = _mapping(response.json())
            except ValueError:
                raise IntegrityError("Invalid JSON response.") from None
            if "errors" in doc or "data" not in doc:
                raise IntegrityError("Invalid JSON:API document.")
            return doc
        finally:
            _close(response)

    def _one(self, url):
        return _mapping(self._document(url)["data"])

    def _pages(self, url):
        """Consume only requested pages. Never return a truncated success."""
        if not url:
            raise IntegrityError("Missing collection link.")
        seen, ids, total = set(), set(), None
        collection = urlsplit(url)
        while url:
            self._check_session()
            if seen:
                segment = urlsplit(url)
                if collection.scheme and segment[:3] != collection[:3]:
                    raise IntegrityError("Pagination link points to another collection.")
            if url in seen or len(seen) >= 10000:
                raise IntegrityError("Pagination cycle or excessive page count.")
            seen.add(url)
            doc = self._document(url)
            if not isinstance(doc["data"], list):
                raise IntegrityError("Expected a collection.")
            links = _mapping(doc.get("links", {}))
            count = _mapping(doc.get("meta", {})).get("total")
            if count is None:
                count = _mapping(links.get("meta", {})).get("total")
            if count is not None:
                if type(count) is not int or count < 0 or total not in (None, count):
                    raise IntegrityError("Collection count changed during traversal.")
                total = count
            for row in doc["data"]:
                if not isinstance(row, dict):
                    raise IntegrityError("Expected a JSON object.")
                item_id = row.get("id")
                if not isinstance(item_id, str) or not item_id or item_id in ids:
                    raise IntegrityError("Missing or repeated item ID in collection.")
                ids.add(item_id)
                yield row
            url = _link(links.get("next"))
        if total is not None and total != len(ids):
            raise IntegrityError("Incomplete collection. The item count changed.")


class Project(OSFCore):
    _types = ("nodes", "registrations")

    def __init__(self, json, session=None, *, kind=None):
        super().__init__(json.get("data", json), session)
        self.kind = self.data.get("type", kind or "nodes")
        attrs = self.attributes
        self.title = attrs.get("title")
        self.description = attrs.get("description")
        self.date_created = attrs.get("date_created")
        self.date_modified = attrs.get("date_modified")
        self._storages_url = _related(self.data)
        if self.id and hasattr(self.session, "authorize"):
            permissions = attrs.get("current_user_permissions")
            if not isinstance(permissions, list) or not all(isinstance(p, str) for p in permissions):
                permissions = []
            self.session.authorize(self.id, self.kind, permissions)

    def __str__(self):
        return f"<Project [{self.id}]>"

    @property
    def storages(self):
        for row in self._pages(self._storages_url):
            yield Storage(row, self.session, project_id=self.id)

    def storage(self, provider="osfstorage"):
        matches = [store for store in self.storages if provider in (store.id, store.provider)]
        if len(matches) != 1:
            raise OSFException("Storage provider is unavailable or ambiguous.")
        return matches[0]

    @property
    def children(self):
        for row in self._pages(_related(self.data, "children") or self._resource("children")):
            _identifier(row["id"])
            if row.get("type", self.kind) != self.kind:
                raise IntegrityError("Unexpected component type.")
            yield Project({"data": row}, self.session, kind=self.kind)

    def _resource(self, relation):
        if self.kind not in self._types:
            raise IntegrityError("Unsupported resource type.")
        return self._build_url(self.kind, _identifier(self.id), relation)

    @property
    def wikis(self):
        return self._pages(_related(self.data, "wikis") or self._resource("wikis"))

    @property
    def logs(self):
        return self._pages(_related(self.data, "logs") or self._resource("logs"))

    def wiki_versions(self, wiki_id):
        return self._pages(self._build_url("wikis", _identifier(wiki_id), "versions"))

    def wiki_content(self, wiki_id, version_id=None):
        self._check_session()
        parts = ["wikis", _identifier(wiki_id)]
        if version_id is not None:
            parts.extend(("versions", _identifier(version_id)))
        response = self._get(self._build_url(*parts, "content"), stream=True)
        try:
            _expect(response, 200)
            limit = 16 * 1024**2
            content = _read(response.raw, limit + 1)
            if len(content) > limit:
                raise IntegrityError("Wiki content exceeded the 16 MiB limit.")
            return content
        finally:
            _close(response)


def _binary(fp):
    if isinstance(fp, io.TextIOBase) or "b" not in getattr(fp, "mode", "b"):
        raise ValueError("File has to be opened in binary mode.")


def _read(source, length):
    """Report a dropped or corrupt body as a client error that callers handle."""
    try:
        return source.read(length)
    except (http.client.HTTPException, EOFError, zlib.error, gzip.BadGzipFile):
        raise TransportError("Response body interrupted.") from None


def _copy(source, sink, length, *digests):
    n = 0
    if length <= 0:
        raise ValueError("A positive buffer length is required.")
    while chunk := _read(source, length):
        if not isinstance(chunk, (bytes, memoryview, bytearray)):
            raise ValueError("File has to be opened in binary mode.")
        if sink is not None and sink.write(chunk) != len(chunk):
            raise OSError("Short write.")
        for digest in digests:
            digest.update(chunk)
        n += len(chunk)
    return n


def copyfileobj(fsrc, fdst, total, length=16384):
    size = _copy(fsrc, fdst, length)
    if total is not None and size != total:
        raise IntegrityError("Incomplete byte stream.")


def _copy_hashed(source, sink, *, include_md5):
    """Copy or discard bytes while computing the required digests in one pass."""
    digests = [hashlib.sha256()]
    if include_md5:
        digests.append(hashlib.md5(usedforsecurity=False))
    size = _copy(source, sink, 256 * 1024, *digests)
    return size, {digest.name: digest.hexdigest() for digest in digests}


@dataclass
class _Source:
    stream: object
    size: int
    digests: dict


@contextmanager
def _source(fp, *, include_md5=False):
    """Hash from the current position. Spool only non-seekable sources."""
    _binary(fp)
    try:
        start = fp.tell()
        fp.seek(start)
    except (AttributeError, OSError):
        start, spool = 0, tempfile.TemporaryFile()
    else:
        spool = None
    try:
        size, digests = _copy_hashed(fp, spool, include_md5=include_md5)
        stream = fp if spool is None else spool
        stream.seek(start)
        yield _Source(stream, size, digests)
    finally:
        if spool is not None:
            spool.close()


def _params(url, kind, name=None):
    query = parse_qs(urlsplit(url).query, keep_blank_values=True)
    if ("kind" in query and query["kind"] != [kind]) or "name" in query or "conflict" in query:
        raise PolicyError("Ambiguous mutation parameters.")
    params = {} if "kind" in query else {"kind": kind}
    if name is not None:
        params["name"] = _segment(name)
    return params


def _put_bytes(session, project_id, url, source, name=None, *, etag=None):
    headers = {"Content-Type": "application/octet-stream", "Content-Length": str(source.size)}
    if etag:
        headers["If-Match"] = etag
    return session.put(url, project_id=project_id, params=_params(url, "file", name),
                       data=source.stream if source.size else b"", headers=headers)


def _dispatch(send, status, operation, confirm, *, capture=None):
    """Make one mutation. Verify state independently. Never replay on ambiguity."""
    error = None
    try:
        response = send()
    except (TransportError, OSError) as exc:
        error = exc
    else:
        try:
            code = response.status_code
            if code == status and capture is not None:
                try:
                    capture(_mapping(response.json()).get("data"))
                except (ValueError, IntegrityError, TransportError):
                    # An incomplete success response cannot establish the outcome.
                    # Confirmation will re-list the parent instead of using a hint.
                    pass
            if code != status:
                if 400 <= code < 500 and code != 408:
                    _expect(response, status, operation)
                error = HTTPError(f"Unexpected {operation} response.", status=code)
        finally:
            _close(response)
    try:
        result = confirm()
    except (OSError, OSFException, ValueError) as exc:
        raise IndeterminateWrite(
            f"{operation} could not be verified. Inspect the remote state before retrying.",
            operation=operation,
        ) from exc
    if error is not None:
        raise IndeterminateWrite(
            f"{operation} has the expected remote state but completion is uncertain. "
            "Inspect the version history before retrying.", operation=operation,
        ) from error
    return result


class _Entry(OSFCore):
    def __init__(self, json, session=None, *, project_id=None, parent=None):
        super().__init__(json, session)
        self._parent = parent
        a = self.attributes
        self.node = project_id or a.get("node")
        if a.get("node") and self.node != a["node"]:
            raise IntegrityError("Entry belongs to a different project.")
        provider = getattr(parent, "provider", None)
        self.provider = a.get("provider") or provider
        if provider and self.provider != provider:
            raise IntegrityError("Entry belongs to a different storage provider.")
        self.name = a.get("name")
        self.path = a.get("materialized_path", a.get("path"))
        self.osf_path = a.get("path")
        self.date_created = a.get("date_created")
        self.date_modified = a.get("date_modified")
        self._files_url = _related(self.data)
        self._cache = getattr(parent, "_cache", None)
        self._new_file_url = _link(self._links.get("upload"))
        self._new_folder_url = _link(self._links.get("new_folder"))
        self._delete_url = _link(self._links.get("delete"))
        self._move_url = _link(self._links.get("move"))

    def _write_link(self, name):
        self._check_session()
        url = _link(self._links.get(name))
        if not self.node or not url or not self.provider:
            raise PolicyError("A project, explicit provider and write link are required.")
        parts = urlsplit(url)
        if parts.scheme:
            prefix = f"/v1/resources/{self.node}/providers/{self.provider}/"
            if not parts.path.startswith(prefix):
                raise PolicyError("Write target does not match the selected provider.")
            if self.provider == "osfstorage" and isinstance(self, File):
                target = unquote(parts.path[len(prefix):])
                # Official OSF Storage routes identify a file by its opaque
                # object ID. Self-hosted path-based doubles use its OSF path.
                if (parts.hostname or "").lower().endswith(".osf.io") or re.fullmatch(
                        r"[0-9a-fA-F]{24}", self.id or ""):
                    if not self.id or target != self.id:
                        raise PolicyError("Write link identifies a different OSF Storage file.")
                elif target != self.id and target != (self.osf_path or "").lstrip("/"):
                    raise PolicyError("Write link does not identify the selected file.")
            if name == "delete" and parts.path.endswith("/"):
                raise PolicyError("Refusing to remove a folder.")
        if hasattr(self.session, "require_write"):
            self.session.require_write(self.node)
        if hasattr(self.session, "advertise"):
            self.session.advertise(self.node, {name: url})
        return url


class File(_Entry):
    last_sha256 = None
    last_etag = None

    def __init__(self, json, session=None, **context):
        super().__init__(json, session, **context)
        self._upload_url = self._new_file_url
        self._download_url = _link(self._links.get("download"))
        self._html_url = _link(self._links.get("html"))
        self.hashes = _mapping(_mapping(self.attributes.get("extra") or {}).get("hashes") or {})
        self.size = self.attributes.get("size")
        if self.size is not None and (type(self.size) is not int or self.size < 0):
            raise IntegrityError("Invalid file size.")
        self.guid = self.attributes.get("guid")
        self.version = self.attributes.get("current_version")

    def __str__(self):
        return f"<File [{self.id}, {self.path}]>"

    @property
    def html_url(self):
        self._check_session()
        url = self._html_url
        if not url or _UNSAFE_VIEW_URL.search(url):
            raise IntegrityError("Missing or invalid view URL.")
        parsed = urlsplit(url)
        origin = getattr(getattr(self.session, "profile", None), "web", None)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.query or parsed.fragment
                or (origin and parsed.netloc != urlsplit(origin).netloc)):
            raise PolicyError("Refusing an untrusted or private view URL.")
        return url

    @property
    def download(self):
        self._check_session()
        return self._download_url

    def _digest(self):
        for algorithm, length in (("sha256", 64), ("md5", 32)):
            digest = self.hashes.get(algorithm)
            if digest:
                if (not isinstance(digest, str) or len(digest) != length
                        or not re.fullmatch("[0-9a-fA-F]+", digest)):
                    raise IntegrityError("Invalid remote checksum.")
                return algorithm, digest.lower()
        return None, None

    def write_to(self, fp):
        """Write and verify bytes, leaving caller-owned streams open."""
        self._download_into(fp)

    def _download_into(self, fp):
        """Return the computed SHA-256, discarding bytes if no sink was supplied."""
        self.last_sha256 = None
        self.last_etag = None
        if fp is not None:
            _binary(fp)
        self._check_session()
        response = self._get(self.download, stream=True)
        try:
            return self._receive_full(response, fp)
        finally:
            _close(response)

    def _receive_full(self, response, fp):
        algorithm, expected = self._digest()
        _expect(response, 200)
        headers = {k.lower(): v for k, v in response.headers.items()}
        tag = headers.get("etag", "")
        if re.fullmatch(r'"[!#-~]+"', tag):
            self.last_etag = tag
        mime = headers.get("content-type", "").partition(";")[0].lower()
        if not expected and mime in ("text/html", "application/vnd.api+json"):
            raise IntegrityError("Unexpected web or API response in place of file bytes.")
        body = response.raw
        coding = headers.get("content-encoding", "identity").lower()
        size = headers.get("content-length")
        if coding == "gzip":
            if not isinstance(body, gzip.GzipFile):
                body = gzip.GzipFile(fileobj=body)
            size = None
        elif coding not in ("", "identity"):
            raise IntegrityError("Unsupported file encoding.")
        if size is not None and not re.fullmatch("[0-9]{1,24}", str(size)):
            raise IntegrityError("Invalid response length.")
        actual, digests = _copy_hashed(body, fp, include_md5=algorithm == "md5")
        if ((self.size is not None and actual != self.size)
                or (size is not None and actual != int(size))):
            raise IntegrityError("Download size mismatch.")
        if expected and digests[algorithm] != expected:
            raise IntegrityError("Download checksum mismatch.")
        self.last_sha256 = digests["sha256"]
        return digests["sha256"]

    def resume_to(self, fp, *, etag):
        """Resume into an isolated, seekable binary partial, never a final file.

        Supply the quoted strong ETag from a prior request (last_etag).
        Check the final SHA-256 before accepting a verified range. A stale
        validator or server without range support triggers a full replacement.
        """
        _binary(fp)
        self._check_session()
        self.last_sha256 = self.last_etag = None
        if not (fp.seekable() and fp.readable() and fp.writable()):
            raise ValueError("Expected a readable and writable seekable partial file.")
        algorithm, expected = self._digest()
        if algorithm != "sha256" or self.size is None:
            raise IntegrityError("A fresh SHA-256 and size are required for resume.")
        offset = fp.seek(0, io.SEEK_END)
        strong = isinstance(etag, str) and re.fullmatch(r'"[!#-~]+"', etag)
        if strong and 0 < offset < self.size and self._etag() in (None, etag):
            response = self._get(self.download, stream=True, headers={
                "Range": f"bytes={offset}-", "If-Range": etag, "Accept-Encoding": "identity",
            })
            try:
                status = response.status_code
                if status == 200:
                    fp.seek(0)
                    fp.truncate()
                    self._receive_full(response, fp)
                    return
                if status not in (206, 416):
                    _expect(response, 206)
                headers = {k.lower(): v for k, v in response.headers.items()}
                valid = (status == 206 and headers.get("etag") == etag
                         and headers.get("content-encoding", "identity") == "identity"
                         and headers.get("content-range") == f"bytes {offset}-{self.size-1}/{self.size}"
                         and str(headers.get("content-length", self.size-offset)) == str(self.size-offset))
                if valid:
                    digest = hashlib.sha256()
                    fp.seek(0)
                    if _copy(fp, None, 256 * 1024, digest) != offset:
                        raise IntegrityError("Partial file changed.")
                    fp.seek(offset)
                    try:
                        count = _copy(response.raw, fp, 256 * 1024, digest)
                        if count != self.size-offset or digest.hexdigest() != expected:
                            raise IntegrityError("Resumed content failed verification.")
                    except BaseException:
                        fp.seek(offset)
                        fp.truncate()
                        raise
                    self.last_etag = etag
                    self.last_sha256 = digest.hexdigest()
                    return
            finally:
                _close(response)
        fp.seek(0)
        fp.truncate()
        self.write_to(fp)

    def _matches(self, source, *, verify=False):
        if self.size is not None and self.size != source.size:
            return False
        name, digest = self._digest()
        if name and (not verify or name == "sha256"):
            return source.digests[name] == digest
        if not verify:
            return False
        return self._download_into(None) == source.digests["sha256"]

    def _fresh(self):
        if self._endpoint:
            row = self._one(self._endpoint)
            current = File(row, self.session, project_id=self.node, parent=self._parent)
        elif self._parent is not None:
            current = self._parent._find(self.name, refresh=True)
        else:
            raise PolicyError("Cannot independently verify file identity.")
        if (not isinstance(current, File) or current.id != self.id or current.name != self.name
                or current.path != self.path or current.provider != self.provider
                or current.attributes.get("kind") != "file"):
            raise IntegrityError("Remote file changed identity or location.")
        return current

    def _guarded(self):
        self._check_session()
        fresh = self._fresh()
        if (self.version != fresh.version or self.date_modified != fresh.date_modified
                or self._digest() != fresh._digest() or self.size != fresh.size):
            raise IntegrityError("Remote file changed. Resolve the path again.")
        return fresh

    def _etag(self):
        tag = self.attributes.get("etag")
        return tag if isinstance(tag, str) and re.fullmatch(r'"[!#-~]+"', tag) else None

    def _update(self, source):
        fresh = self._guarded()
        url = fresh._write_link("upload")

        def confirm():
            observed = fresh._fresh()
            if not observed._matches(source, verify=True):
                raise IntegrityError("Updated content differs from the input.")
            # OSF Storage keeps the current version when the bytes are unchanged.
            versions = {self.version + 1} if type(self.version) is int else set()
            if versions and fresh.size == source.size and fresh._digest() == (
                    "sha256", source.digests["sha256"]):
                versions.add(self.version)
            if versions and type(observed.version) is int and observed.version not in versions:
                raise IntegrityError("Unexpected version after update.")
            return observed

        try:
            current = _dispatch(lambda: _put_bytes(self.session, self.node, url, source,
                                                   etag=fresh._etag()),
                                200, "update", confirm)
        except BaseException:
            if self._parent is not None:
                self._parent._invalidate()
            raise
        if self._parent is not None:
            self._parent._remember(current)
        self.__dict__.update(current.__dict__)

    def update(self, fp):
        with _source(fp) as source:
            self._update(source)

    def remove(self):
        if self._parent is None:
            raise PolicyError("Delete requires a freshly resolved parent.")
        fresh = self._guarded()
        if fresh.attributes.get("delete_allowed") is False:
            raise PolicyError("The server disabled deletion.")
        url = fresh._write_link("delete")
        headers = {"If-Match": fresh._etag()} if fresh._etag() else {}

        def confirm():
            rows = self._parent._index(refresh=True)
            if self.name in rows or any(row["id"] == self.id for row in rows.values()):
                raise IntegrityError("Delete could not be independently verified.")

        self._parent._invalidate()
        _dispatch(lambda: self.session.delete(url, project_id=self.node, headers=headers),
                  204, "remove", confirm)


class ContainerMixin:
    """Bounded traversal and transaction-scoped parent indexes."""
    def _invalidate(self):
        if self._cache is not None:
            self._cache.pop(self._files_url, None)

    def _remember(self, entry):
        if self._cache is not None and self._files_url in self._cache:
            self._cache[self._files_url][entry.name] = entry.data

    def _confirm_created(self, name, hint):
        # Re-fetch metadata using the API link in a create response when
        # available. A WaterButler response can omit that link, use a
        # different ID space or provide only an opaque provider path.
        if isinstance(hint, dict):
            links = _mapping(hint.get("links", {}))
            api = getattr(self.session, "base_url", None)
            for key in ("info", "self"):
                endpoint = _link(links.get(key))
                if not api or not endpoint or not endpoint.startswith(api.rstrip("/") + "/files/"):
                    continue
                row = self._one(endpoint)
                attrs = _mapping(row.get("attributes"))
                expected = (self.path or "/").rstrip("/") + "/" + name
                if (attrs.get("materialized_path") == expected and attrs.get("name") == name
                        and attrs.get("kind") == "file" and row.get("id")):
                    return self._make(row)
                break
        return self._find(name, refresh=True)

    def _index(self, *, refresh=False):
        self._check_session()
        if refresh:
            self._invalidate()
        if self._cache is not None and self._files_url in self._cache:
            return self._cache[self._files_url]
        rows = {}
        for row in self._pages(self._files_url):
            attrs = row.get("attributes")
            if not isinstance(attrs, dict):
                raise IntegrityError("Expected a JSON object.")
            name = _segment(attrs.get("name"))
            if attrs.get("kind") not in ("folder", "file"):
                raise IntegrityError("Unknown directory entry type.")
            if name in rows:
                raise IntegrityError("Ambiguous filename in directory.")
            rows[name] = row
        if self._cache is not None:
            self._cache[self._files_url] = rows
        return rows

    def _make(self, row):
        attrs = row["attributes"]
        path = attrs.get("materialized_path")
        if path is not None:
            expected = (self.path or "/").rstrip("/") + "/" + attrs["name"]
            if not isinstance(path, str) or path.strip("/") != expected.strip("/"):
                raise IntegrityError("Directory entry does not belong to the selected path.")
        cls = Folder if attrs["kind"] == "folder" else File
        return cls(row, self.session, project_id=self.node, parent=self)

    def _find(self, name, *, refresh=False, folders=None):
        name = _segment(name)
        row = self._index(refresh=refresh).get(name)
        if row is None:
            return None
        if folders:
            # A folder holds its source row. A fresh row or different parent
            # must go through the full model checks again.
            folder = folders.get(id(row))
            if folder is not None and folder._parent is self:
                return folder
        item = self._make(row)
        # Retain a model only after a previous lookup read this directory.
        if folders is not None and isinstance(item, Folder) and item._files_url in self._cache:
            folders[id(row)] = item
        return item

    def _walk(self, kind, recurse=False):
        # Match the original LIFO traversal while retaining one sibling list
        # per ancestor, rather than materializing the entire descendant tree.
        visited = {self._files_url}
        pending = [(self, reversed(self._index().values()))]
        while pending:
            parent, iterator = pending[-1]
            row = next(iterator, None)
            if row is None:
                pending.pop()
                continue
            if row["attributes"]["kind"] == kind:
                yield parent._make(row)
            elif recurse and row["attributes"]["kind"] == "folder":
                folder = parent._make(row)
                if folder._files_url in visited or len(pending) >= 512:
                    raise IntegrityError("Folder cycle or depth limit exceeded.")
                visited.add(folder._files_url)
                pending.append((folder, reversed(folder._index().values())))

    @property
    def files(self):
        return self._walk("file")

    @property
    def folders(self):
        return self._walk("folder")

    def walk_files(self):
        """Yield files under just this directory and its descendants."""
        return self._walk("file", recurse=True)

    def create_folder(self, name, exist_ok=False):
        _segment(name)
        item = self._find(name)
        if item is not None:
            if not isinstance(item, Folder):
                raise FileExistsError(name)
            if not exist_ok:
                raise FolderExistsException(name)
            return item
        return self._mkdir(name, exist_ok)

    def _mkdir(self, name, exist_ok):
        url = self._write_link("new_folder")
        params = _params(url, "folder", name)

        def confirm():
            child = self._find(name, refresh=True)
            if not isinstance(child, Folder) or not child._files_url:
                raise IntegrityError("No matching folder in the selected parent.")
            return child

        self._invalidate()
        try:
            return _dispatch(lambda: self.session.put(url, project_id=self.node, params=params),
                             201, "mkdir", confirm)
        except HTTPError as exc:
            if exc.status != 409:
                raise
            if not exist_ok:
                raise FolderExistsException(name) from exc
            return confirm()

    def _descend(self, segments, create=False, *, folders=None):
        parent = self
        visited = {self._files_url}
        for name in segments:
            item = parent._find(name, folders=folders)
            if item is None:
                if not create:
                    raise FileNotFoundError(name)
                item = parent._mkdir(name, True)
            if not isinstance(item, Folder):
                raise NotADirectoryError(name)
            if item._files_url in visited:
                raise IntegrityError("Folder relationship cycle.")
            visited.add(item._files_url)
            parent = item
        return parent

    def resolve_folder(self, path):
        path = norm_remote_path(path)
        return self._descend(path.split("/") if path else [])

    def resolve(self, path):
        return self._resolve(path, folders=None)

    def _resolve(self, path, folders):
        *segments, name = norm_remote_path(path).split("/")
        child = self._descend(segments, folders=folders)._find(name)
        if child is None:
            raise FileNotFoundError(path)
        if not isinstance(child, File):
            raise IsADirectoryError(path)
        return child


class Folder(_Entry, ContainerMixin):
    def __str__(self):
        return f"<Folder [{self.id}, {self.path}]>"


class Storage(_Entry, ContainerMixin):
    last_action = None

    def __str__(self):
        return f"<Storage [{self.id}]>"

    @property
    def files(self):
        return self._walk("file", recurse=True)

    @contextmanager
    def bulk(self):
        """Reuse only this operation's directory indexes, then discard them."""
        self._check_session()
        if self._cache is not None:
            raise ValueError("This storage already has an active batch.")
        self._cache = {}
        try:
            yield self
        finally:
            self._cache.clear()
            self._cache = None

    def view_links(self, paths):
        """Resolve storage-relative paths in order without downloading file bodies.

        Directory metadata is shared only for this call. A failure discards
        the whole result. As with bulk(), use one batch at a time per storage.
        """
        if isinstance(paths, (str, bytes)):
            raise TypeError("Pass an iterable of paths, not a single path.")
        with self.bulk():
            folders = {}
            links = [self._resolve(path, folders).html_url for path in paths]
            self._check_session()
            return links

    def create_file(self, path, fp, force=False, update=False):
        self.last_action = None
        *segments, name = norm_remote_path(path).split("/")
        _segment(name)
        self._check_session()
        if hasattr(self.session, "require_write"):
            self.session.require_write(self.node)
        # Only an update that can skip an existing file consults its legacy MD5.
        with _source(fp, include_md5=update and not force) as source:
            parent = self._descend(segments, create=True)
            existing = parent._find(name)
            if existing is not None:
                if not isinstance(existing, File):
                    raise IsADirectoryError(path)
                if not (force or update):
                    raise FileExistsError(path)
                if not force and existing._matches(source):
                    self.last_action = "skipped"
                    return
                existing._update(source)
                self.last_action = "updated"
                return

            url = parent._write_link("upload")
            hints = []

            def confirm():
                observed = parent._confirm_created(name, hints[0] if hints else None)
                if not isinstance(observed, File) or not observed._matches(source, verify=True):
                    raise IntegrityError("New file is missing or its content differs.")
                return observed

            try:
                observed = _dispatch(lambda: _put_bytes(self.session, self.node, url, source, name),
                                     201, "create", confirm, capture=hints.append)
            except HTTPError as exc:
                parent._invalidate()
                if exc.status != 409:
                    raise
                # The target was absent before the PUT. Another writer won.
                # Only an equal update can safely converge without overwriting.
                actual = parent._find(name, refresh=True)
                if update and not force and isinstance(actual, File) and actual._matches(source):
                    self.last_action = "skipped"
                    return
                raise FileExistsError(path) from exc
            except BaseException:
                parent._invalidate()
                raise
            parent._remember(observed)
            self.last_action = "created"

