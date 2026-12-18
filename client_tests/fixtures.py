"""Deterministic, in-memory JSON:API fixture shared by offline tests and benchmarks."""
from __future__ import annotations

import hashlib
import io
import time
from types import SimpleNamespace

GUID = "abc12"
API = "https://api.osf.invalid/v2/"
WB = "https://files.osf.invalid/v1/resources/abc12/providers/osfstorage/"
WEB = "https://osf.invalid/"
PAYLOAD = b"\x00d000\xff"

# Digests calculated independently of the streamed body and the writer.
ZERO_DIGESTS = {
    64 << 20: "3b6a07d0d404fab4e23b6d34bc6696a6a312dd92821332385e5af7c01c421351",
    1 << 30: "49bc20df15e412a64472421e13fe86ff1c5165e18b2afccf160d4dc19fe68a14",
    (4 << 30) + 1: "fbb82f7b353676bb562eb82157fcf0ea42c36492ca13ee56dbf82c08b6802c5c",
}


class ZeroBody(io.RawIOBase):
    """Generate a known large response without allocating it in memory."""

    def __init__(self, size):
        super().__init__()
        self.remaining = size

    def read(self, size=-1):
        if size is None or not 0 < size <= (8 << 20):
            raise AssertionError("Expected a bounded read of at most 8 MiB")
        n = min(self.remaining, size)
        self.remaining -= n
        return bytes(n)


class Response:
    def __init__(self, data=None, *, status=200, raw=None, headers=None):
        self.status_code = status
        self.headers = headers or {}
        self.raw = raw
        self.data = data

    def json(self):
        if self.raw is not None:
            raise AssertionError("Payloads must be streamed")
        return {"data": self.data, "links": {"next": None}}

    def close(self):
        if self.raw is not None:
            self.raw.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def relationship(url):
    return {"files": {"links": {"related": {"href": url}}}}


class TreeSession:
    """A fresh session models one project with sorted sibling directories.

    Every GET returns a new page. The same data supports the old .files iterator
    and the new .resolve() operation. Payloads are never fetched over a socket.
    """

    base_url = API
    auth = token = None
    profile = SimpleNamespace(api=API, web=WEB, files="https://files.osf.invalid/")

    def __init__(self, folders=100, files=1, *, latency=0, fault=None, size=None):
        self.latency, self.fault, self.size = latency, fault, size
        self.calls = []
        self.body_gets = 0
        self.folders = [f"d{i:03d}" for i in range(folders)]
        self.tree = {folder: {("item.bin" if files == 1 else f"item{n:03d}.bin"):
                             (b"\x00" + folder.encode() + b"\xff" if files == 1
                              else f"{folder}/{n}".encode())
                             for n in range(files)} for folder in self.folders}

    def build_url(self, *parts):
        return API + "/".join(parts) + "/"

    def authorize(self, project_id, kind, permissions):
        if project_id != GUID or kind != "nodes":
            raise AssertionError("Unexpected project")

    def close(self):
        pass

    def _row(self, folder, filename=None):
        name = filename or folder
        path = folder + "/" + (filename or "")
        if filename and self.size:
            size = self.size
            hashes = {"sha256": ZERO_DIGESTS[size]}
        elif filename:
            value = self.tree[folder][filename]
            size = len(value)
            hashes = {"md5": hashlib.md5(value, usedforsecurity=False).hexdigest(),
                      "sha256": hashlib.sha256(value).hexdigest()}
        else:
            size, hashes = None, {}
        return {
            "type": "files",
            "id": path.replace("/", "-"),
            "attributes": {"name": name, "path": "/" + path, "materialized_path": "/" + path,
                           "kind": "file" if filename else "folder", "size": size,
                           "date_created": None, "date_modified": None, "extra": {"hashes": hashes}},
            "links": {"self": API + "files/" + path, "upload": WB + path,
                      "download": WB + path, "html": WEB + "view/" + folder + "/",
                      "delete": WB + path, "move": WB + path, "new_folder": WB + path},
            "relationships": relationship(API + "dir/" + folder + "/"),
        }

    def get(self, url, *, stream=False, **kwargs):
        self.calls.append(("GET", url))
        if self.latency:
            time.sleep(self.latency)
        if url == API + "guids/abc12/":
            return Response({"type": "nodes", "id": GUID})
        if url == API + "nodes/abc12/":
            return Response({"type": "nodes", "id": GUID, "links": {"self": url},
                             "attributes": {"title": "test", "description": "", "date_created": None,
                                            "date_modified": None, "current_user_permissions": ["read", "write"]},
                             "relationships": relationship(API + "stores/")})
        if url == API + "stores/":
            return Response([{"type": "files", "id": GUID + ":osfstorage",
                              "attributes": {"name": "osfstorage", "provider": "osfstorage",
                                             "path": "/", "node": GUID},
                              "links": {"new_folder": WB, "upload": WB},
                              "relationships": relationship(API + "root/")}])
        if url == API + "root/":
            return Response([self._row(d) for d in self.folders])
        if url.startswith(API + "dir/"):
            folder = url.removeprefix(API + "dir/").strip("/")
            return Response([self._row(folder, name) for name in self.tree[folder]])
        if url.startswith(API + "files/"):
            folder, name = url.removeprefix(API + "files/").strip("/").split("/")
            return Response(self._row(folder, name))
        if url.startswith(WB) and stream:
            folder, name = url.removeprefix(WB).split("/")
            data = self.tree[folder][name]
            self.body_gets += 1
            if self.fault == "truncated":
                data = data[:-1]
            if self.fault == "corrupt":
                data = b"X" + data[1:]
            size = self.size or len(data)
            headers = {} if self.fault == "no_length" else {"Content-Length": str(size)}
            raw = ZeroBody(size) if self.size else io.BytesIO(data)
            return Response(raw=raw, headers=headers)
        raise AssertionError(f"Unexpected GET {url}")

    def put(self, url, *, project_id, params=None, data=None, **kwargs):
        if project_id != GUID or not url.startswith(WB):
            raise AssertionError("Write outside simulated project")
        self.calls.append(("PUT", url))
        folder, name = url.removeprefix(WB).split("/")
        create = not name
        if create:
            name = params["name"]
            if name in self.tree[folder]:
                return Response(status=409)
        elif name not in self.tree[folder]:
            return Response(status=404)
        self.tree[folder][name] = data if isinstance(data, bytes) else data.read()
        return Response(self._row(folder, name), status=201 if create else 200)

    def delete(self, url, *, project_id, **kwargs):
        if project_id != GUID or not url.startswith(WB):
            raise AssertionError("Delete outside simulated project")
        self.calls.append(("DELETE", url))
        folder, name = url.removeprefix(WB).split("/")
        del self.tree[folder][name]
        return Response(status=204)

