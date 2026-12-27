"""Exercise the real CLI and Python API together, without any OSF network calls."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from openosf import OSF, cli
from client_tests.fixtures import API, GUID, PAYLOAD, WEB, TreeSession


class Workflows(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(contextlib.chdir(temp))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("no network")))

    def invoke(self, session, *args, success=True):
        out, err = io.StringIO(), io.StringIO()
        client = OSF(session=session)
        with patch.object(cli, "OSF", return_value=client), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            status = cli.main(["-p", GUID, *args])
        self.assertEqual(status == 0, success, (status, out.getvalue(), err.getvalue()))
        return out.getvalue()

    def test_B01_R07_R09_cli_fetch_and_geturl(self):
        for command in ("geturl", "fetch"):
            with self.subTest(command=command):
                session = TreeSession()
                out = self.invoke(session, command, "d000/item.bin")
                self.assertEqual(len(session.calls), 5 + int(command == "fetch"))
                dirs = [url for method, url in session.calls if url.startswith(API + "dir/")]
                self.assertEqual(dirs, [API + "dir/d000/"])
                if command == "fetch":
                    self.assertEqual(Path("item.bin").read_bytes(), PAYLOAD)
                else:
                    self.assertEqual(out, WEB + "view/d000/\n")
                    self.assertFalse(Path("item.bin").exists())

    def test_batch_geturl_preserves_order_and_shares_directory_reads(self):
        paths = ["d001/item.bin", "osfstorage/d000/item.bin", "d001/item.bin"]
        urls = [WEB + "view/" + d + "/" for d in ("d001", "d000", "d001")]
        for flags in ([], ["--json"]):
            session = TreeSession(2)
            out = self.invoke(session, *flags, "geturl", *paths)
            if flags:
                self.assertEqual([json.loads(line) for line in out.splitlines()],
                                 [dict(schema=1, action="view", url=url) for url in urls])
            else:
                self.assertEqual(out, "".join(url + "\n" for url in urls))
            self.assertEqual(len(session.calls), 6)
            self.assertEqual(session.body_gets, 0)

    def test_batch_geturl_rejects_mixed_providers_and_bad_paths_before_io(self):
        for other in ("github/d000/item.bin", "../item.bin", "d000/"):
            session = TreeSession(1)
            out = self.invoke(session, "geturl", "d000/item.bin", other, success=False)
            self.assertEqual(out, "")
            self.assertFalse(session.calls)

    def test_batch_geturl_never_prints_partial_results(self):
        for flags in ([], ["--json"]):
            session = TreeSession(2)
            self.assertEqual(self.invoke(session, *flags, "geturl", "d000/item.bin",
                                         "d001/missing.bin", success=False), "")
            self.assertFalse(session.body_gets)

    def test_R10_missing_target_fails(self):
        session = TreeSession()
        self.invoke(session, "fetch", "d000/absent.bin", success=False)
        self.assertFalse(Path("absent.bin").exists())
        self.assertEqual(session.body_gets, 0)

    def test_R08_F04_forced_download_and_faults(self):
        path = Path("prior.bin")
        for condition in ("truncated", "corrupt", "no_length"):
            with self.subTest(condition=condition):
                path.write_bytes(b"prior-local-data")
                self.invoke(TreeSession(fault=condition), "fetch", "-f", "d000/item.bin",
                            str(path), success=condition == "no_length")
                self.assertEqual(path.read_bytes(), PAYLOAD if condition == "no_length"
                                 else b"prior-local-data")
                self.assertEqual(set(Path.cwd().iterdir()), {path.resolve()})

    def test_D01_D04_script_compatibility(self):
        session = TreeSession(2)
        client = OSF(session=session)
        store, = list(client.project(GUID).storages)
        self.assertEqual(store.name, "osfstorage")
        files = list(store.files)
        self.assertEqual({f.path for f in files}, {"/d000/item.bin", "/d001/item.bin"})
        for file in files:
            with Path(file.id).open("wb") as fp:
                file.write_to(fp)
            self.assertEqual(hashlib.sha256(Path(file.id).read_bytes()).hexdigest(),
                             file.hashes["sha256"])

    def test_R05_R06_B03_clone_progression(self):
        session = TreeSession(2, 2)
        for i, expected in enumerate([4, 0, 1]):
            with self.subTest(run=i):
                session.body_gets = 0
                if i == 2:
                    session.tree["d000"]["item000.bin"] = b"changed"
                self.invoke(session, "clone", "-U", "output")
                self.assertEqual(session.body_gets, expected)
                for folder, files in session.tree.items():
                    for name, data in files.items():
                        self.assertEqual((Path("output/osfstorage") / folder / name).read_bytes(), data)

    def test_R20_F09_verify_a_relocated_clone_without_network(self):
        import shutil
        session = TreeSession(2)
        self.invoke(session, "clone", "--manifest", "snapshot")
        shutil.copytree("snapshot", "restored")
        shutil.rmtree("snapshot")
        session.calls.clear()
        self.invoke(session, "clone", "--verify-manifest", "restored")
        Path("restored/osfstorage/d000/item.bin").write_bytes(b"broken")
        self.invoke(session, "clone", "--verify-manifest", "restored", success=False)
        self.assertFalse(session.calls)

    def test_B02_bulk_indexes_expire_after_operation(self):
        session = TreeSession()
        store = OSF(session=session).project(GUID).storage()
        with store.bulk():
            for _ in range(100):
                self.assertEqual(store.resolve("d000/item.bin").size, len(PAYLOAD))
        self.assertEqual(len(session.calls), 5)
        session.tree["d000"]["item.bin"] = b"new"
        self.assertEqual(store.resolve("d000/item.bin").size, 3)
        self.assertEqual(len(session.calls), 7)

    def test_W06_D02_update_and_presence(self):
        session = TreeSession(2)
        store = OSF(session=session).project(GUID).storage()
        target = "d000/item.bin"
        source = Path("source.bin")
        for changed in (False, True):
            content = b"changed" if changed else PAYLOAD
            source.write_bytes(content)
            with source.open("rb") as fp:
                store.create_file(target, fp, update=True)
            self.assertEqual(sum(method == "PUT" for method, _ in session.calls), int(changed))
            self.assertEqual(session.tree["d000"]["item.bin"], content)
        store.resolve(target).remove()
        self.assertNotIn("item.bin", session.tree["d000"])
        self.assertIn("item.bin", session.tree["d001"])
        with self.assertRaises(FileNotFoundError):
            store.resolve(target)


class Loopback(unittest.TestCase):
    """Real urllib traffic against a private local fixture on an ephemeral port."""

    def setUp(self):
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        from urllib.parse import parse_qsl, urlsplit
        from openosf.session import Profile
        from client_tests.fixtures import WB

        tree = self.tree = TreeSession(1)
        self.requests = []
        calls = self.requests

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def reply(self, status, data=None, *, binary=False):
                body = data if binary else (json.dumps(data)
                                            .replace(API, base + "/v2/")
                                            .replace(WB, base + urlsplit(WB).path)
                                            .encode() if data is not None else b"")
                self.send_response(status)
                self.send_header("Content-Type", "application/octet-stream" if binary
                                 else "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def dispatch(self):
                path = urlsplit(self.path)
                calls.append((self.command, path.path))
                key = self.headers.get("Authorization")
                if key not in {"Bearer synthetic-writer", "Bearer synthetic-reader"}:
                    return self.reply(401)
                writer = key == "Bearer synthetic-writer"
                if self.command == "GET" and path.path == "/oauth2/profile":
                    return self.reply(200, {"id": "account", "scope": [
                        "osf.full_write" if writer else "osf.full_read"]})
                if self.command == "GET" and path.path.startswith("/v2/"):
                    result = tree.get(API + path.path[4:])
                    return self.reply(result.status_code, result.json())
                if not path.path.startswith(urlsplit(WB).path):
                    return self.reply(404)
                link = WB + path.path.removeprefix(urlsplit(WB).path)
                if self.command == "GET":
                    try:
                        with tree.get(link, stream=True) as response:
                            return self.reply(200, response.raw.read(), binary=True)
                    except KeyError:
                        return self.reply(404)
                if not writer:
                    return self.reply(403)
                if self.command == "PUT":
                    size = int(self.headers.get("Content-Length", "-1"))
                    if not 0 <= size <= (1 << 20):
                        return self.reply(413)
                    result = tree.put(link, project_id=GUID, data=self.rfile.read(size),
                                      params=dict(parse_qsl(path.query)))
                    return self.reply(result.status_code, result.json())
                result = tree.delete(link, project_id=GUID)
                return self.reply(result.status_code)

            do_GET = do_PUT = do_DELETE = dispatch

        server = self.enterContext(HTTPServer(("127.0.0.1", 0), Handler))
        base = f"http://127.0.0.1:{server.server_port}"
        self.profile = Profile(base + "/v2/", base, base, WEB, official=True)
        # Never allow a bug in profile selection to reach an outside service.
        import socket
        connect = socket.create_connection

        def local_only(address, *args, **kwargs):
            if address != server.server_address:
                raise AssertionError("Unexpected network destination")
            return connect(address, *args, **kwargs)

        self.enterContext(patch("socket.create_connection", local_only))
        worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(server.shutdown)

    def client(self, role="writer"):
        from datetime import date
        from openosf.session import OSFSession
        session = OSFSession(profile=self.profile, token="synthetic-" + role,
                             allow_write=True, timeout=2, max_retries=0,
                             clock=lambda: getattr(self, "today", date(2026, 12, 18)))
        return self.enterContext(OSF(session=session))

    def test_S01_W01_W04_W05_W10_http_round_trip(self):
        name = "d000/roundtrip.bin"
        store = self.client().project(GUID).storage()
        store.create_file(name, io.BytesIO(b""))
        with self.assertRaises(FileExistsError):
            store.create_file(name, io.BytesIO(b"unrequested"))
        payload = bytes(range(256)) * 1024
        store.create_file(name, io.BytesIO(payload), update=True)
        store.create_file(name, io.BytesIO(payload), update=True)
        second = self.client().project(GUID).storage()
        buffer = io.BytesIO()
        second.resolve(name).write_to(buffer)
        self.assertEqual(buffer.getvalue(), payload)
        second.resolve(name).remove()
        with self.assertRaises(FileNotFoundError):
            self.client().project(GUID).storage().resolve(name)
        self.assertEqual(self.tree.tree["d000"], {"item.bin": PAYLOAD})
        self.assertEqual([v for v, _ in self.requests if v != "GET"], ["PUT", "PUT", "DELETE"])
        self.assertIn(("GET", "/oauth2/profile"), self.requests)

    def test_A04_O03_W06_W10_http_cli_consent(self):
        from dataclasses import replace
        from openosf.session import PROFILES
        # A self-hosted test profile keeps this replay independent of wall time.
        self.enterContext(patch.dict(PROFILES, {"test": replace(self.profile, official=False)}))
        self.enterContext(patch.dict(os.environ, {"OSF_TOKEN": "wrong-profile",
                                                "OPENOSF_TEST_TOKEN": "synthetic-writer"}, clear=True))
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(contextlib.chdir(temp))

        def invoke(*args, expected=0):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = cli.main(["--profile", "test", "-p", GUID, *args])
            self.assertEqual(status, expected, err.getvalue())
            for secret in ("synthetic-writer", "wrong-profile"):
                self.assertNotIn(secret, out.getvalue() + err.getvalue())
            return out.getvalue()

        source, remote = "source.bin", "d000/test.bin"
        Path(source).write_bytes(PAYLOAD)
        invoke("upload", source, remote, expected=1)
        self.assertFalse(self.requests)
        invoke("--allow-write", "upload", source, remote)
        invoke("--allow-write", "upload", "-U", source, remote)
        self.assertIn("osfstorage/" + remote, invoke("ls"))
        invoke("fetch", remote)
        self.assertEqual(Path("test.bin").read_bytes(), PAYLOAD)
        invoke("--allow-write", "rm", remote)
        self.assertNotIn(remote, invoke("ls"))
        self.assertEqual([v for v, _ in self.requests if v != "GET"], ["PUT", "DELETE"])
        self.assertEqual(self.tree.tree["d000"], {"item.bin": PAYLOAD})

    def test_O07_T03_T05_grant_denied_and_cutover(self):
        from datetime import date
        from openosf.exceptions import PolicyError
        for role in ("reader", "writer"):
            file = self.client(role).project(GUID).storage().resolve("d000/item.bin")
            if role == "writer":
                self.today = date(2027, 2, 19)
            with self.assertRaises(PolicyError):
                file.update(io.BytesIO(b"blocked"))
            dest = io.BytesIO()
            file.write_to(dest)
            self.assertEqual(dest.getvalue(), PAYLOAD)
        self.assertTrue(all(method == "GET" for method, _ in self.requests))


if __name__ == "__main__":
    unittest.main()
