"""Contract tests for OpenOSF model reads and verified file writes.

All URLs target in-memory fixtures. No network or real credentials required.
"""
import gzip
import hashlib
import http.client
import io
import unittest
from contextlib import nullcontext
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from openosf.api import OSF
from openosf.models import (File, Folder, Project, Storage, IndeterminateWrite,
                            copyfileobj)
from openosf.exceptions import (OSFException, FolderExistsException, IntegrityError,
                                PolicyError, HTTPError, TransportError)


def rel(url):
    return {"links": {"related": {"href": url}}}


def page(rows, more=None):
    return {"data": rows, "links": {"next": more}}


def response(payload=None, status=200, body=b""):
    return SimpleNamespace(json=lambda: deepcopy(payload), status_code=status,
                           headers={}, raw=io.BytesIO(body), close=lambda: None)


def resource(path, kind="file", data=b"data", version=1):
    leaf = path.rstrip("/").rsplit("/", 1)[-1]
    entity = {"id": f"id-{path}", "attributes": {"name": leaf, "path": f"/id-{leaf}",
              "materialized_path": path, "provider": "osfstorage", "kind": kind},
              "links": {"upload": "put"+path, "self": "meta"+path}}
    if kind == "folder":
        entity["links"]["new_folder"] = "mkdir"+path+"?kind=folder"
        entity["relationships"] = {"files": rel("ls"+path)}
    else:
        entity["attributes"].update(size=len(data), current_version=version,
            extra={"hashes": {"sha256": hashlib.sha256(data).hexdigest()}})
        entity["links"].update(download="get"+path, delete="del"+path,
                               html="https://osf.invalid/view"+path)
    return entity


class Server:
    """In-memory JSON:API and file service with distinct read and write links."""
    def __init__(self):
        self.token = self.auth = None
        self.generation = 0
        self.calls = []
        self.data = {}
        self.fault = None
        self.rows = {
            "guids/abc12": {"data": {"type": "nodes"}},
            "nodes/abc12": {"data": {"id": "abc12", "type": "nodes",
               "attributes": {"title": "Seed", "current_user_permissions": ["read", "write"]},
               "relationships": {"files": rel("providers"), "children": rel("children")}}},
            "providers": page([], "more"),
            "more": page([{"id": "abc12:osfstorage", "attributes": {"node": "abc12",
                    "provider": "osfstorage", "name": "Storage", "path": "/"},
                    "relationships": {"files": rel("ls/")}, "links": {
                    "new_folder": "mkdir/?kind=folder", "upload": "put/"}}]),
            "ls/": page([]),
        }

    def build_url(self, *parts):
        return "/".join(parts)

    def token_auth(self, token):
        self.token, self.auth = token, None
        self.generation += 1

    def basic_auth(self, user, password):
        self.token, self.auth = None, (user, password)
        self.generation += 1

    def authorize(self, project_id, kind, permissions):
        self.allow = "write" in permissions and kind == "nodes"

    def require_write(self, project_id):
        if project_id != "abc12" or not self.allow:
            raise PolicyError("Denied")

    def get(self, url, stream=False):
        self.calls.append(("GET", url))
        if stream:
            return response(body=self.data[url])
        if url.startswith("meta"):
            return response({"data": self._item(url[4:])})
        return response(self.rows[url])

    def _item(self, path):
        parent, _, _ = path.rpartition("/")
        return next(x for x in self.rows["ls"+parent+"/"]["data"]
                    if x["attributes"]["materialized_path"] == path)

    def put(self, url, *, project_id, params, data=b"", headers=None):
        self.require_write(project_id)
        self.calls.append(("PUT", url))
        if isinstance(self.fault, int):
            return response(status=self.fault)
        if url.startswith("mkdir"):
            base = url[5:].split("?")[0]
            path = base + params["name"] + "/"
            self.rows["ls"+base]["data"].append(resource(path, "folder"))
            self.rows["ls"+path] = page([])
            return response({"data":{}}, 409 if self.fault == "race" else 201)
        assert params.get("kind") == "file"
        payload = data if isinstance(data, bytes) else data.read()
        assert int(headers["Content-Length"]) == len(payload)
        base = url[3:]
        path = base + params.get("name", "")
        self.data["get"+path] = payload
        if "name" in params:
            self.rows["ls"+base]["data"].append(resource(path, data=payload))
            status = 201
        else:
            old = self._item(path)
            version = old["attributes"]["current_version"]
            old.update(resource(path, data=payload, version=version+1))
            status = 200
        if self.fault == "lost":
            raise TransportError("Broken after commit")
        return response({"data":{}}, status)

    def delete(self, url, *, project_id, **kwargs):
        self.require_write(project_id)
        self.calls.append(("DELETE", url))
        path = url[3:]
        parent = path.rpartition("/")[0] + "/"
        self.rows["ls"+parent]["data"].remove(self._item(path))
        del self.data["get"+path]
        return response(status=204)


class Models(unittest.TestCase):
    def setUp(self):
        self.mock = Server()
        self.api = OSF(session=self.mock)
        self.project = self.api.project("abc12")
        self.store = self.project.storage()

    def test_P01_login(self):
        self.assertFalse(self.api.can_login)
        self.api.login("name", "secret")
        self.assertEqual((self.api.username, self.api.password), ("name","secret"))
        self.api.login("also", "ignored", "pat")
        self.assertEqual(self.api.token, "pat")
        self.assertIsNone(self.api.username)
        with self.assertRaises(OSFException):
            self.api.login()

    def test_guid_rejects_a_different_project_then_accepts_a_corrected_response(self):
        for kind in ("nodes", "registrations"):
            with self.subTest(kind=kind):
                row = self.mock.rows["guids/abc12"]["data"]
                row.update(type=kind, id="other")
                self.mock.calls.clear()
                with self.assertRaises(IntegrityError):
                    self.api.guid("abc12")
                with self.assertRaises(IntegrityError):
                    self.api.project("abc12")
                self.assertEqual(self.mock.calls, [("GET", "guids/abc12")] * 2)
                row["id"] = "abc12"
                self.assertEqual(self.api.guid("abc12"), kind)
                del row["id"]
                self.assertEqual(self.api.guid("abc12"), kind)

    def test_P02_types(self):
        self.mock.rows["guids/abc12"]["data"]["type"] = "registrations"
        self.mock.rows["registrations/abc12"] = {"data": dict(
            self.mock.rows["nodes/abc12"]["data"], type="registrations")}
        with self.assertRaises(PolicyError):
            self.api.project("abc12").storage().create_file("x", io.BytesIO(b"v"))
        self.mock.rows["guids/abc12"]["data"]["type"] = "preprints"
        with self.assertRaises(OSFException):
            self.api.project("abc12")
        with self.assertRaises(ValueError):
            self.api.project("../nodes")

    def test_P03_P04_P05_R12(self):
        self.assertEqual(str(self.project), "<Project [abc12]>")
        self.assertEqual(self.store.provider, "osfstorage")
        self.assertEqual(self.store.node, "abc12")
        self.assertIs(self.store.session, self.mock)
        self.assertEqual([s.name for s in self.project.storages], ["Storage"])
        with self.assertRaises(RuntimeError):
            self.project.storage("github")
        self.mock.rows["ls/"] = page([resource("/a"),resource("/abc/", "folder")])
        self.mock.rows["ls/abc/"] = page([resource("/abc/b"),resource("/abc/n/", "folder")])
        self.mock.rows["ls/abc/n/"] = page([resource("/abc/n/c")])
        self.assertEqual([f.name for f in self.store.files], ["c","b","a"])
        folder, = self.store.folders
        self.assertEqual([f.name for f in folder.files], ["b"])
        self.assertEqual([f.name for f in folder.folders], ["n"])
        f = self.store.resolve("/abc/b")
        self.assertEqual((f.name, f.path, f.osf_path, f.size), ("b","/abc/b","/id-b",4))
        self.assertEqual(f.html_url, "https://osf.invalid/view/abc/b")
        self.assertEqual(f.download,"get/abc/b")
        self.assertIsNone(f.guid)

    def test_B01_R10(self):
        self.mock.rows["ls/"] = page([resource(f"/d{i}/","folder") for i in range(100)])
        self.mock.rows["ls/d0/"] = page([resource("/d0/f")])
        self.mock.data["get/d0/f"] = b"data"
        f = self.store.resolve("d0/f")
        out = io.BytesIO()
        f.write_to(out)
        self.assertEqual(out.getvalue(), b"data")
        self.assertEqual(self.mock.calls[-3:], [("GET","ls/"),("GET","ls/d0/"),("GET","get/d0/f")])
        with self.assertRaises(FileNotFoundError):
            self.store.resolve("d0/absent")
        with self.assertRaises(IsADirectoryError):
            self.store.resolve("d0")

    def test_W01_W02_W04_W05_W06_W07_W10(self):
        stream = io.BytesIO(b"ignore\x00value")
        stream.seek(6)
        target = "foo/a.bin"
        self.assertIsNone(self.store.create_file(target, stream))
        self.assertEqual(self.store.last_action, "created")
        self.assertEqual(self.mock.data["get/foo/a.bin"], b"\x00value")
        with self.assertRaises(FileExistsError):
            self.store.create_file(target, io.BytesIO(b"no"))
        self.store.create_file(target, io.BytesIO(b"\x00value"), update=True)
        self.assertEqual(self.store.last_action, "skipped")
        self.assertEqual(sum(m=="PUT" for m,_ in self.mock.calls),2)
        self.store.create_file(target, io.BytesIO(b"\x00value"), force=True, update=True)
        self.assertEqual(self.store.last_action, "updated")
        self.store.create_file(target, io.BytesIO(b""), update=True)
        self.assertEqual(self.mock.data["get/foo/a.bin"], b"")
        f = self.store.resolve(target)
        f.update(io.BytesIO(b"restored"))
        self.assertEqual(self.mock.data["get/foo/a.bin"], b"restored")
        self.assertIsNone(f.remove())
        self.assertEqual(sum(m=="DELETE" for m,_ in self.mock.calls), 1)
        with self.assertRaises(FileNotFoundError):
            self.store.resolve(target)

    def test_W03(self):
        self.mock.fault="race"
        folder=self.store.create_folder("x", exist_ok=True)
        self.assertIsInstance(folder,Folder)
        with self.assertRaises(FolderExistsException):
            self.store.create_folder("x")

    def test_only_skippable_uploads_need_a_local_md5(self):
        with patch("openosf.models.hashlib.md5", side_effect=AssertionError("Unused MD5")):
            self.store.create_file("a", io.BytesIO(b"first"))
            self.store.create_file("a", io.BytesIO(b"second"), force=True, update=True)
            self.store.resolve("a").update(io.BytesIO(b"third"))
        self.assertEqual(self.mock.data["get/a"], b"third")

        # Legacy metadata can still avoid a redundant PUT, even for a pipe.
        md5 = hashlib.md5(b"third", usedforsecurity=False).hexdigest()
        self.mock._item("/a")["attributes"]["extra"]["hashes"] = {"md5": md5}
        self.mock.calls.clear()
        self.store.create_file("a", SimpleNamespace(read=io.BytesIO(b"third").read), update=True)
        self.assertEqual(self.store.last_action, "skipped")
        self.assertEqual(self.mock.calls, [("GET", "ls/")])

    def test_forced_identical_update_accepts_an_unchanged_version(self):
        # OSF Storage returns the current version when the content hash is unchanged.
        self.store.create_file("a", io.BytesIO(b"same"))

        def keep(url, *, data, **kwargs):
            data.read()
            return response({"data": {}}, 200)

        with patch.object(self.mock, "put", side_effect=keep) as put:
            self.store.create_file("a", io.BytesIO(b"same"), force=True)
            put.assert_called_once()
        self.assertEqual(self.store.last_action, "updated")
        self.assertEqual(self.store.resolve("a").version, 1)

        # Changed bytes must still produce exactly the next version.
        def stale(url, *, data, **kwargs):
            payload = data.read()
            self.mock.data["get/a"] = payload
            self.mock._item("/a").update(resource("/a", data=payload, version=1))
            return response({"data": {}}, 200)

        with patch.object(self.mock, "put", side_effect=stale), self.assertRaises(IndeterminateWrite):
            self.store.create_file("a", io.BytesIO(b"new"), force=True)

    def test_interrupted_or_corrupt_bodies_are_reported_as_transport_errors(self):
        damaged = bytearray(gzip.compress(b"data" * 100))
        damaged[15] ^= 0xFF
        damaged[16] ^= 0xFF

        def dropped(size=-1):
            raise http.client.IncompleteRead(b"")

        bodies = {
            "dropped": lambda: SimpleNamespace(read=dropped),
            "corrupt": lambda: gzip.GzipFile(fileobj=io.BytesIO(bytes(damaged))),
            "truncated": lambda: gzip.GzipFile(fileobj=io.BytesIO(gzip.compress(b"data")[:12])),
            "not gzip": lambda: gzip.GzipFile(fileobj=io.BytesIO(b"plain text")),
        }
        self.store.create_file("a", io.BytesIO(b"data"))
        item = self.store.resolve("a")
        for name, body in bodies.items():
            reply = SimpleNamespace(status_code=200, headers={}, raw=body(), close=lambda: None)
            with self.subTest(name=name), patch.object(self.mock, "get", return_value=reply):
                with self.assertRaises(TransportError):
                    item.write_to(io.BytesIO())

        # A failed readback after an upload must still warn against a blind retry.
        real = self.mock.get

        def readback(url, stream=False):
            if stream:
                return SimpleNamespace(status_code=200, headers={}, raw=bodies["dropped"](),
                                       close=lambda: None)
            reply = real(url)
            payload = reply.json()
            for row in payload["data"] if isinstance(payload["data"], list) else [payload["data"]]:
                row["attributes"].pop("extra", None)
            return response(payload)

        with patch.object(self.mock, "get", side_effect=readback), self.assertRaises(IndeterminateWrite):
            self.store.create_file("b", io.BytesIO(b"data"))

    def test_create_conflict_only_skips_equal_unforced_updates(self):
        winner = resource("/a")
        winner["attributes"]["extra"]["hashes"] = {
            "md5": hashlib.md5(b"data", usedforsecurity=False).hexdigest()}

        def race(*args, **kwargs):
            self.mock.rows["ls/"] = page([winner])
            return response(status=409)

        for data, options, expected in [
            (b"data", {"update": True}, "skipped"),
            (b"oops", {"update": True}, None),
            (b"data", {"update": True, "force": True}, None),
            (b"data", {}, None),
        ]:
            with self.subTest(data=data, options=options):
                self.mock.rows["ls/"] = page([])
                pipe = SimpleNamespace(read=io.BytesIO(data).read)
                with patch.object(self.mock, "put", side_effect=race) as put:
                    with self.assertRaises(FileExistsError) if expected is None else nullcontext():
                        self.store.create_file("a", pipe, **options)
                    put.assert_called_once()
                self.assertEqual(self.store.last_action, expected)

    def test_upload_readback_hashes_once_and_checks_both_digests(self):
        row = resource("/a")
        hashes = row["attributes"]["extra"]["hashes"]
        source = SimpleNamespace(size=4, digests=hashes.copy())
        hashes.clear()
        item = File(row, self.mock)
        self.mock.data["get/a"] = b"data"
        with patch("openosf.models.hashlib.sha256", wraps=hashlib.sha256) as sha256:
            self.assertTrue(item._matches(source, verify=True))
            self.assertEqual(sha256.call_count, 1)
        self.assertEqual(item.last_sha256, source.digests["sha256"])

        # Matching remote MD5 alone does not verify the intended upload.
        self.mock.data["get/a"] = b"oops"
        row["attributes"]["extra"]["hashes"] = {
            "md5": hashlib.md5(b"oops", usedforsecurity=False).hexdigest()}
        item = File(row, self.mock)
        self.assertFalse(item._matches(source, verify=True))
        self.mock.data["get/a"] = b"data"
        with self.assertRaises(IntegrityError):
            item._matches(source, verify=True)
        self.assertIsNone(item.last_sha256)

    def test_W12(self):
        self.mock.fault="lost"
        with self.assertRaises(IndeterminateWrite):
            self.store.create_file("a", io.BytesIO(b"committed"))
        self.assertEqual(sum(m=="PUT" for m,_ in self.mock.calls),1)
        self.assertEqual(self.mock.data["get/a"], b"committed")
        self.assertIsInstance(self.store.resolve("a"), File)


    def test_P02_B02_direct_and_complete_guid_shortcuts(self):
        self.mock.rows["guids/abc12"] = self.mock.rows["nodes/abc12"]
        self.mock.calls.clear()
        self.assertEqual(self.api.project("abc12").title, "Seed")
        self.assertEqual(self.mock.calls, [("GET", "guids/abc12")])
        self.mock.calls.clear()
        self.assertEqual(self.api.project("abc12", kind="nodes").id, "abc12")
        self.assertEqual(self.mock.calls, [("GET", "nodes/abc12")])
        with self.assertRaises(OSFException):
            self.api.project("abc12", kind="users")
        self.mock.rows["nodes/abc12"]["data"]["id"] = "other"
        with self.assertRaises(IntegrityError):
            self.api.project("abc12", kind="nodes")

    def test_R12_R13_F03_page_integrity(self):
        for n in (0,1,10,100,101,110,251):
            with self.subTest(n=n):
                rows = [resource("/f"+str(i)) for i in range(n)]
                self.mock.rows["ls/"] = dict(page(rows[:100],"tail"), meta={"total":n})
                self.mock.rows["tail"] = page(rows[100:])
                self.assertEqual({x.id for x in self.store.files}, {x["id"] for x in rows})
        for invalid in (page([], "ls/"), page([resource("/f"), resource("/f")]),
                        page([resource("/x", "unknown")]), dict(page([]),meta={"total":2}),
                        {"errors":[]}, {"data":{"x":"y"}}):
            self.mock.rows["ls/"] = invalid
            with self.assertRaises(IntegrityError):
                list(self.store.files)
        folder = resource("/a/", "folder")
        folder["relationships"]["files"] = rel("ls/")
        self.mock.rows["ls/"] = page([folder])
        with self.assertRaises(IntegrityError):
            list(self.store.files)

    def test_R11_F04_F09(self):
        payload = b"data"
        row = resource("/blob")
        f = File(row, self.mock)
        self.mock.data["get/blob"] = payload
        with self.assertRaises(ValueError):
            f.write_to(io.StringIO())
        self.assertIsNone(f.write_to(io.BytesIO()))
        self.assertEqual(f.last_sha256, hashlib.sha256(payload).hexdigest())
        self.mock.data["get/blob"] = b"oops"
        with self.assertRaises(IntegrityError):
            f.write_to(io.BytesIO())
        self.assertIsNone(f.last_sha256)
        compressed = gzip.compress(payload)
        obj = response(body=compressed)
        obj.headers = {"Content-Encoding": "gzip", "Content-Length": str(len(compressed))}
        self.mock.get = lambda url, **kwargs: obj
        out = io.BytesIO()
        f.write_to(out)
        self.assertEqual(out.getvalue(), payload)
        del row["attributes"]["extra"], row["attributes"]["size"]
        row["links"].pop("download")
        f = File(row, self.mock)
        self.assertIsNone(f.size)
        self.assertEqual(f.hashes, {})
        with self.assertRaises(IntegrityError):
            f.write_to(io.BytesIO())

    def test_O08_O09_identity_and_signed_link(self):
        self.mock.rows["ls/"] = page([resource("/a")])
        with self.store.bulk():
            f = self.store.resolve("a")
            self.api.login(token="another")
            with self.assertRaises(PolicyError):
                self.store.resolve("a")
            with self.assertRaises(PolicyError):
                f.write_to(io.BytesIO())
        row = resource("/a")
        for url in ("https://osf.invalid/a?key=signed", "javascript:alert(1)",
                    "https://user:pw@osf.invalid/"):
            row["links"]["html"] = url
            with self.assertRaises(PolicyError):
                _ = File(row, self.mock).html_url

    def test_W04_W13_protect_stale_delete_and_update(self):
        src = SimpleNamespace(read=io.BytesIO(b"value").read)
        self.store.create_file("data",src)
        f = self.store.resolve("data")
        self.mock._item("/data")["attributes"]["current_version"] += 1
        with self.assertRaises(IntegrityError):
            f.remove()
        with self.assertRaises(IntegrityError):
            f.update(io.BytesIO(b"other"))
        self.assertEqual([m for m,_ in self.mock.calls if m!="GET"], ["PUT"])
        with self.assertRaises(ValueError):
            self.store.create_file("text",io.StringIO(""))

    def test_W15_4xx_no_replay(self):
        for code in (400,403,404,405,412,413,415,422):
            with self.subTest(code=code):
                self.mock.fault=code
                self.mock.calls.clear()
                with self.assertRaises(HTTPError) as error:
                    self.store.create_file("blob",io.BytesIO(b"data"))
                self.assertEqual(error.exception.status,code)
                self.assertEqual(sum(m=="PUT" for m,_ in self.mock.calls),1)

    def test_W11_wrong_target_and_parent(self):
        row = resource("/a")
        row["id"] = "f" * 24
        base = "https://files.osf.io/v1/resources/abc12/providers/osfstorage/"
        row["links"]["delete"] = base + "e" * 24
        self.mock.rows["ls/"] = page([row])
        with self.assertRaises(PolicyError):
            self.store.resolve("a").remove()
        self.assertFalse(any(m == "DELETE" for m, _ in self.mock.calls))
        row["attributes"]["materialized_path"] = "/wrong/a"
        with self.assertRaises(IntegrityError):
            self.store.resolve("a")

    def test_R14_R15_R19(self):
        self.mock.rows["children"] = page([dict(self.project.data,id="child")])
        self.assertEqual([item.id for item in self.project.children], ["child"])
        self.mock.rows["ls/"] = page([resource("/a/", "folder"),resource("/b/", "folder")])
        self.mock.rows["ls/a/"] = page([resource("/a/one")])
        self.assertEqual([f.name for f in self.store.resolve_folder("a").walk_files()], ["one"])
        self.assertNotIn(("GET","ls/b/"),self.mock.calls)
        self.mock.rows["nodes/abc12/wikis"] = page([{"id":"wiki1"}])
        self.mock.rows["nodes/abc12/logs"] = page([{"id":"log1"}])
        self.mock.rows["wikis/wiki1/versions"] = page([{"id":"1"}])
        self.mock.data["wikis/wiki1/versions/1/content"] = b"revision one"
        self.assertEqual(list(self.project.wikis), [{"id":"wiki1"}])
        self.assertEqual(list(self.project.logs), [{"id":"log1"}])
        self.assertEqual(list(self.project.wiki_versions("wiki1")), [{"id":"1"}])
        self.assertEqual(self.project.wiki_content("wiki1", "1"),b"revision one")
        with self.assertRaises(ValueError):
            self.project.wiki_content("wiki1","../content")

    def test_P07_copyfileobj(self):
        sink = io.BytesIO()
        self.assertIsNone(copyfileobj(io.BytesIO(b"abcdef"),sink,6,2))
        self.assertEqual(sink.getvalue(),b"abcdef")
        with self.assertRaises(IntegrityError):
            copyfileobj(io.BytesIO(b"short"),sink,6)

    def test_F05_stable_range_and_restart(self):
        f = File(resource("/a"), self.mock)
        for reason in ("valid", "full", "unsatisfiable", "changed", "bad-range", "weak"):
            with self.subTest(reason=reason):
                requests = []

                def read(url, *, stream, headers=None):
                    requests.append(headers)
                    if not headers or reason == "full":
                        return response(body=b"data")
                    self.assertEqual(headers["Range"], "bytes=2-")
                    self.assertEqual(headers["If-Range"], '"v1"')
                    if reason == "unsatisfiable":
                        return response(status=416)
                    r = response(status=206, body=b"ta" if reason == "valid" else b"xx")
                    r.headers = {"ETag": '"v2"' if reason=="changed" else '"v1"',
                                 "Content-Range": "bytes 1-3/4" if reason=="bad-range" else "bytes 2-3/4"}
                    return r

                self.mock.get = read
                target = io.BytesIO(b"da")
                etag = 'W/"v1"' if reason == "weak" else '"v1"'
                self.assertIsNone(f.resume_to(target, etag=etag))
                self.assertEqual(target.getvalue(), b"data")
                self.assertEqual(f.last_sha256, hashlib.sha256(b"data").hexdigest())
                self.assertEqual(len(requests), 1 if reason in ("valid","full","weak") else 2)

    def test_F05_corrupt_suffix_rolled_back(self):
        f = File(resource("/a"), self.mock)
        partial = io.BytesIO(b"da")
        res = response(status=206, body=b"zz")
        res.headers = {"ETag": '"v1"', "Content-Range": "bytes 2-3/4"}
        self.mock.get = lambda *a, **kw: res
        with self.assertRaises(IntegrityError):
            f.resume_to(partial, etag='"v1"')
        self.assertEqual(partial.getvalue(), b"da")
        self.assertIsNone(f.last_sha256)

    def test_B02_B04_batch_reuse(self):
        self.mock.rows["ls/"] = page([resource("/a")])
        self.mock.calls.clear()
        with self.store.bulk():
            for _ in range(100):
                self.store.create_file("a",io.BytesIO(b"data"),update=True)
        self.assertEqual(self.mock.calls,[("GET","ls/")])
        self.mock.rows["ls/"] = page([])
        with self.assertRaises(FileNotFoundError):
            self.store.resolve("a")


if __name__ == "__main__":
    unittest.main()
