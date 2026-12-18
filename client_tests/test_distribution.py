"""S05, S08, S09. Build and exercise artifacts without touching a real installation."""
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from client_tests.test_models import Server, resource
from openosf.session import PROFILES
from scripts import build_openosf, check_openosf


class Packages(unittest.TestCase):
    def test_S08_S09_compatibility_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native, compat, cli = build_openosf.build(root / "dist")
            other = build_openosf.build(root / "second")
            for first, again in zip((native, compat, cli), other):
                self.assertEqual(first.read_bytes(), again.read_bytes())
                with ZipFile(first) as zf:
                    self.assertIsNone(zf.testzip())
                    if first == native:
                        self.assertFalse(any(f.startswith("osfclient/") for f in zf.namelist()))
                    if first != cli:
                        zf.extractall(root)
            result = subprocess.check_output([sys.executable, "-I", "-B", str(cli), "--version"],
                                             text=True, cwd=tmp)
            self.assertEqual(result.strip(), "openosf " + build_openosf.VERSION)
            code = """
from osfclient import OSF
from openosf import OSF as Current
from osfclient.api import OSF as Old
from osfclient.cli import config_from_file, list_, init, clone, fetch, geturl, upload, remove
from osfclient.models import Project, Storage, File, Folder, OSFSession, OSFCore
from osfclient.models.file import File as OldFile, ContainerMixin, copyfileobj
from osfclient.models.project import Project as OldProject
from osfclient.models.storage import Storage as OldStorage
from osfclient.models.core import OSFCore as OldCore
from osfclient.models.session import OSFSession as OldSession
from osfclient.exceptions import OSFException, FolderExistsException, UnauthorizedException
from osfclient.utils import norm_remote_path, checksum
assert Current is OSF is Old
assert File is OldFile and Project is OldProject and Storage is OldStorage
assert OSFSession is OldSession and OSFCore is OldCore
assert not OSF().can_login and config_from_file() == {}
"""
            subprocess.run([sys.executable, "-B", "-E", "-S", "-c", code], check=True, cwd=tmp)
            self.assertEqual(subprocess.check_output([sys.executable, "-B", "-E", "-S", "-m",
                                                      "osfclient", "-v"], cwd=tmp, text=True).strip(),
                             "osf " + build_openosf.VERSION)

    def test_S05_reject_production_and_unconfigured_private_test(self):
        for profile in ("production", "test", "uat1"):
            out = io.StringIO()
            with patch.dict(os.environ, {}, clear=True), \
                    patch("sys.argv", ["check", "--private-write", "--profile", profile]), \
                    patch("scripts.check_openosf.OSFSession", side_effect=AssertionError), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(check_openosf.main(), 1)
                self.assertEqual(json.loads(out.getvalue())["requests"], 0)

    def test_S05_sandbox_roundtrip(self):
        provider = Server()
        provider.profile = PROFILES["uat1"]
        provider.subject = "actor"
        provider.verify_grants = lambda: None
        provider.rows["nodes/abc12"]["data"]["attributes"].update(
            public=False, current_user_permissions=["read", "write", "admin"])
        name = "/openosf-sentinel.txt"
        provider.rows["ls/"]["data"].append(resource(name, data=b"seed"))
        provider.data["get"+name] = b"seed"
        report = {}
        check_openosf.private(provider, provider, "uat1", "abc12", "actor",
                              sha256(b"seed").hexdigest(), report)
        self.assertEqual(report["bytes"], 512)
        self.assertEqual(list(provider.data), ["get"+name])
        self.assertEqual([verb for verb, _ in provider.calls if verb != "GET"],
                         ["PUT", "PUT", "DELETE"])
        for wrong in ("actor2", ""):
            with self.assertRaises(ValueError):
                check_openosf.private(provider, provider, "uat1", "abc12", wrong,
                                      sha256(b"seed").hexdigest(), {})

