"""Stand-in repositories for offline tests, on a loopback port. They follow the published API contracts.

They show that the adapters send what the documents describe. They are not evidence that a real repository
accepts it.
"""
import hashlib
import json
import re
import threading
from email.parser import BytesParser
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import HTTPSHandler, OpenerDirector, ProxyHandler, build_opener

from deposit.transport import NoRedirect

TOKEN = "synthetic-token-0001"


def loopback(port) -> OpenerDirector:
    """An opener whose HTTPS connections all end at the stand-in server. Host headers stay as sent."""
    class Local(HTTPSHandler):
        def https_open(self, req):
            return self.do_open(lambda host, timeout=None, **_: HTTPConnection("127.0.0.1", port, timeout=timeout), req)
    return build_opener(ProxyHandler({}), Local(), NoRedirect())


class Provider:
    def __init__(self, test):
        self.requests, self.faults, self.records = [], {}, {}
        provider = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def handle_any(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                parts = urlsplit(self.path)
                provider.requests.append((self.command, self.headers["Host"], self.path, dict(self.headers), body))
                fault = provider.faults.get((self.command, sum(r[0] == self.command for r in provider.requests)))
                status, reply, headers = 404, None, {}
                if fault != "drop_before":
                    if isinstance(fault, tuple):
                        status, headers = fault
                    else:
                        status, reply = provider.route(self.command, self.headers, parts.path, parse_qs(parts.query), body)
                if fault in ("drop_before", "drop_after"):
                    self.close_connection = True
                    self.connection.close()
                    return
                raw = b"" if reply is None else json.dumps(reply).encode()
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_any
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.handle_error = lambda *_: None
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()
        test.addCleanup(self.server.server_close)
        test.addCleanup(self.server.shutdown)
        self.opener = loopback(self.server.server_port)

    def writes(self):
        return [(m, p) for m, _, p, _, _ in self.requests if m != "GET"]


def md5(data):
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


class FakeDataverse(Provider):
    host = "demo.dataverse.org"

    def route(self, method, headers, path, query, body):
        ok = lambda data, status=200: (status, {"status": "OK", "data": data})  # noqa: E731
        if path == "/api/licenses":
            return ok([{"id": 1, "name": "CC0 1.0", "uri": "http://creativecommons.org/publicdomain/zero/1.0", "active": True},
                       {"id": 2, "name": "CC BY 4.0", "uri": "http://creativecommons.org/licenses/by/4.0", "active": True}])
        if headers.get("X-Dataverse-key") != TOKEN:
            return 401, {"status": "ERROR", "message": "User with token not found"}
        if path == "/api/users/:me":
            return ok({"identifier": "@tester"})
        if path == "/api/dataverses/sandbox" and method == "GET":
            return ok({"alias": "sandbox"})
        if path == "/api/dataverses/sandbox/datasets" and method == "POST":
            version = json.loads(body)["datasetVersion"]
            fields = {f["typeName"]: f["value"] for f in version["metadataBlocks"]["citation"]["fields"]}
            if not {"title", "author", "datasetContact", "dsDescription", "subject"} <= set(fields):
                return 400, {"status": "ERROR"}
            ident = 100 + len(self.records)
            self.records[ident] = dict(version, id=ident, versionState="DRAFT", files=[], locks=[],
                                       datasetPersistentId=f"doi:10.5072/FK2/T{ident}")
            return ok({"id": ident, "persistentId": f"doi:10.5072/FK2/T{ident}"}, 201)
        if path == "/api/mydata/retrieve":
            return 200, {"success": True, "data": {"items": [
                {"entity_id": i, "name": next(f["value"] for f in r["metadataBlocks"]["citation"]["fields"]
                                              if f["typeName"] == "title")} for i, r in self.records.items()]}}
        match = re.fullmatch(r"/api/datasets/(\d+)(/.*)?", path)
        record = self.records.get(int(match[1])) if match else None
        if not record:
            return 404, {"status": "ERROR"}
        rest = match[2] or ""
        if method == "GET" and rest == "":
            return ok({"id": record["id"], "latestVersion": {k: v for k, v in record.items() if k != "locks"}})
        if method == "GET" and rest == "/versions/:draft":
            return ok(record)
        if method == "GET" and rest == "/locks":
            return ok([{"lockType": k} for k in record["locks"]])
        if method == "POST" and rest == "/add":
            form = BytesParser().parsebytes(b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
            parts = {p.get_param("name", header="content-disposition"): p for p in form.get_payload()}
            info = json.loads(parts["jsonData"].get_payload(decode=True))
            assert info["tabIngest"] == "false"
            # The parser drops nothing from binary parts, so take the exact bytes from the request.
            mark = headers["Content-Type"].split("boundary=")[1].encode()
            data = body.split(b"--" + mark)[2].split(b"\r\n\r\n", 1)[1][:-2]
            name = re.search(rb'name="file"; filename="([^"]*)"', body)[1].decode()
            number = 1000 + len(record["files"])
            record["files"].append({"label": name, "restricted": info["restrict"] == "true", "dataFile": {
                "id": number, "filename": name, "filesize": len(data), "md5": md5(data),
                "checksum": {"type": "MD5", "value": md5(data)}}})
            return ok({"files": []})
        if method == "POST" and rest == "/files/actions/:set-embargo":
            wanted = json.loads(body)
            for f in record["files"]:
                if f["dataFile"]["id"] in wanted["fileIds"]:
                    f["dataFile"]["embargo"] = {"dateAvailable": wanted["dateAvailable"], "reason": wanted["reason"]}
            return ok({"message": "Files were embargoed"})
        if method == "POST" and rest == "/submitForReview":
            record["locks"].append("InReview")
            return ok({"inReview": True})
        if method == "POST" and rest == "/actions/:publish" and query == {"type": ["major"]}:
            record["versionState"] = "RELEASED"
            return ok({"id": record["id"]})
        return 404, {"status": "ERROR"}


class FakeInvenio(Provider):
    host = "sandbox.zenodo.org"

    def route(self, method, headers, path, query, body):
        if headers.get("Authorization") != "Bearer " + TOKEN:
            return 403, {"message": "Permission denied."}
        if path == "/api/user/records":
            return 200, {"hits": {"hits": list(self.records.values()), "total": len(self.records)}}
        if path == "/api/records" and method == "POST":
            data = json.loads(body)
            ident = f"t{len(self.records)}abc-12345"
            data["metadata"]["resource_type"]["title"] = {"en": "Dataset"}
            for c in data["metadata"]["creators"]:
                c["person_or_org"]["name"] = c["person_or_org"]["family_name"] + ", " + c["person_or_org"]["given_name"]
            self.records[ident] = {**data, "id": ident, "is_published": False, "status": "draft", "entries": {}, "pids": {}}
            return 201, self.view(ident)
        match = re.fullmatch(r"/api/records/([a-z0-9-]+)(/draft)?(/.*)?", path)
        record = self.records.get(match[1]) if match else None
        if not record or (match[2] and record["is_published"]):
            return 404, {"message": "The persistent identifier does not exist."}
        rest = match[3] or ""
        if method == "GET" and rest == "":
            return 200, self.view(match[1])
        if method == "GET" and rest == "/files":
            return 200, {"enabled": True, "entries": [self.entry(k, v) for k, v in record["entries"].items()]}
        if method == "POST" and rest == "/files":
            for f in json.loads(body):
                if f["key"] in record["entries"]:
                    return 400, {"message": "File with key already exists."}
                record["entries"][f["key"]] = {"data": None, "done": False}
            return 201, {"entries": []}
        match_file = re.fullmatch(r"/files/([^/]+)/(content|commit)", rest)
        if match_file and method in ("PUT", "POST"):
            entry = record["entries"][unquote(match_file[1])]
            if match_file[2] == "content":
                assert headers["Content-Type"] == "application/octet-stream"
                entry["data"] = body
            else:
                entry["done"] = True
            return 200, self.entry(unquote(match_file[1]), entry)
        if method == "PUT" and rest == "/review":
            record["review"] = json.loads(body)
            return 200, {"status": "created"}
        if method == "POST" and rest == "/actions/submit-review" and record.get("review"):
            record["status"] = "in_review"
            return 202, self.view(match[1])
        if method == "POST" and rest == "/actions/publish":
            record.update(is_published=True, status="published", pids={"doi": {"identifier": "10.5072/zenodo.1"}})
            return 202, self.view(match[1])
        return 404, None

    def view(self, ident):
        return {k: v for k, v in self.records[ident].items() if k not in ("entries", "review")}

    @staticmethod
    def entry(key, value):
        if not value["done"]:
            return {"key": key, "status": "pending"}
        return {"key": key, "status": "completed", "size": float(len(value["data"])), "checksum": "md5:" + md5(value["data"])}


class FakeFigshare(Provider):
    """Upload parts live on another host and must not receive the account token."""
    host = "api.figshare.com"
    part = 700000

    def route(self, method, headers, path, query, body):
        if headers["Host"] == "fup-eu-west-1.figshare.com":
            assert "Authorization" not in headers, "Account token sent to the upload host"
            token, _, number = path.removeprefix("/upload/").partition("/")
            blob = self.uploads[token]
            if method == "GET":
                size = blob["size"]
                return 200, {"token": token, "parts": [
                    {"partNo": n + 1, "startOffset": at, "endOffset": min(at + self.part, size) - 1, "status": "PENDING"}
                    for n, at in enumerate(range(0, size, self.part))]}
            blob["parts"][int(number)] = body
            return 200, None
        if headers.get("Authorization") != "token " + TOKEN:
            return 403, {"message": "Invalid token"}
        if path == "/v2/account":
            return 200, {"id": 77}
        if path == "/v2/account/licenses":
            return 200, [{"value": 1, "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"},
                         {"value": 2, "name": "CC0", "url": "https://creativecommons.org/publicdomain/zero/1.0/"}]
        if path == "/v2/account/articles" and method == "POST":
            data = json.loads(body)
            assert isinstance(data["license"], int)
            ident = 9000 + len(self.records)
            self.uploads = getattr(self, "uploads", {})
            self.records[ident] = {
                "id": ident, "title": data["title"], "is_public": False, "status": "draft", "curation_status": None,
                "authors": [{"full_name": a["name"]} for a in data["authors"]], "files": [], "is_embargoed": False,
                "license": {"value": data["license"], "url": "https://creativecommons.org/licenses/by/4.0/"},
                "url_private_html": f"https://figshare.com/account/articles/{ident}", "doi": ""}
            return 201, {"entity_id": ident, "location": f"https://api.figshare.com/v2/account/articles/{ident}", "warnings": []}
        if path == "/v2/account/articles":
            return 200, [{"id": r["id"], "title": r["title"]} for r in self.records.values()]
        match = re.fullmatch(r"/v2/account/articles/(\d+)(/.*)?", path)
        record = self.records.get(int(match[1])) if match else None
        if not record:
            return 404, {"message": "Not found"}
        rest = match[2] or ""
        if method == "GET" and rest == "":
            return 200, {k: v for k, v in record.items() if k != "files"}
        if rest == "/files" and method == "GET":
            return 200, [f for f in record["files"]] if query.get("page") == ["1"] else []
        if rest == "/files" and method == "POST":
            data = json.loads(body)
            number = 500 + len(record["files"])
            self.uploads[f"up{number}"] = {"size": data["size"], "parts": {}}
            record["files"].append({"id": number, "name": data["name"], "size": data["size"], "supplied_md5": data["md5"],
                                    "computed_md5": "", "status": "created"})
            return 201, {"location": f"https://api.figshare.com/v2/account/articles/{record['id']}/files/{number}"}
        number = re.fullmatch(r"/files/(\d+)", rest)
        if number:
            row = next(f for f in record["files"] if f["id"] == int(number[1]))
            if method == "GET":
                return 200, {**row, "upload_url": f"https://fup-eu-west-1.figshare.com/upload/up{row['id']}"}
            blob = self.uploads[f"up{row['id']}"]
            data = b"".join(blob["parts"][n] for n in sorted(blob["parts"]))
            row.update(computed_md5=md5(data), size=len(data), status="available")
            return 202, None
        if rest == "/embargo" and method == "PUT":
            data = json.loads(body)
            record.update(is_embargoed=data["is_embargoed"], embargo_date=data["embargo_date"])
            return 205, None
        if rest == "/publish" and method == "POST":
            record["curation_status"] = "pending"
            return 201, {"location": f"https://api.figshare.com/v2/articles/{record['id']}"}
        return 404, None


class FakeDryad(Provider):
    host = "sandbox.datadryad.org"

    def route(self, method, headers, path, query, body):
        if headers.get("Authorization") != "Bearer " + TOKEN:
            return 401, {"error": "Unauthorized"}
        if path == "/api/v2/test":
            return 200, {"message": "Welcome application owner", "user_id": 5}
        if path == "/api/v2/datasets" and method == "POST":
            ident = f"doi:10.7959/dryad.t{len(self.records)}"
            self.records[ident] = {**json.loads(body), "identifier": ident, "id": 31, "versionStatus": "in_progress",
                                   "curationStatus": "In progress", "files": {},
                                   "license": "https://creativecommons.org/publicdomain/zero/1.0/",
                                   "_links": {"stash:version": {"href": "/api/v2/versions/31"}}}
            return 201, self.view(ident)
        if path == "/api/v2/versions/31/files":
            record = next(iter(self.records.values()))
            rows = [{"path": k, "size": len(v), "mimeType": "application/octet-stream", "status": "created"}
                    for k, v in record["files"].items()]
            return 200, {"_embedded": {"stash:files": rows if query["page"] == ["1"] else []}}
        match = re.fullmatch(r"/api/v2/datasets/([^/]+)(?:/files/([^/]+))?", path)
        ident = unquote(match[1]) if match else None
        if ident not in self.records:
            return 404, {"error": "not-found"}
        record = self.records[ident]
        if match[2] and method == "PUT":
            record["files"][unquote(match[2])] = body
            return 201, {"path": unquote(match[2]), "size": len(body)}
        if method == "PATCH":
            assert headers["Content-Type"] == "application/json-patch+json"
            assert json.loads(body) == [{"op": "replace", "path": "/versionStatus", "value": "submitted"}]
            record.update(versionStatus="submitted", curationStatus="Submitted")
            return 202, self.view(ident)
        return 200, self.view(ident)

    def view(self, ident):
        return {k: v for k, v in self.records[ident].items() if k != "files"}
