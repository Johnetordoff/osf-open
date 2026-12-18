"""Verify direct DeepSeek distribution from a clean extraction, with no API calls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from clients import deepseek_release as release


GATEWAY = "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/"
SHARED = "https://study-ledger-research.pages.dev/mcp"


class ReleaseTests(unittest.TestCase):
    version = "0.3.0"
    directory = Path("downloads")
    endpoint = SHARED
    registry = SHARED
    digest = "0b29cd0ff62ff57b46b087dd6944342675467331939459eac5738825e54e55e8"

    def setUp(self):
        self.zip = release.ROOT / self.directory / (release.NAME + ".zip")
        self.assertEqual(hashlib.sha256(self.zip.read_bytes()).hexdigest(), self.digest)
        base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="ledger test ")))
        self.root = base / release.NAME
        with ZipFile(self.zip) as archive:
            self.assertIsNone(archive.testzip())
            self.assertCountEqual(archive.namelist(), [release.NAME + "/" + f for f in (
                *release.FILES, "README.md", "harness/cordis.patch.yml",
                "harness/package.json", "harness/LICENSE")])
            archive.extractall(base)

    def run_local(self, *args):
        return subprocess.run([sys.executable, "-E", "-B", "-S", *args], cwd=self.root,
                              check=True, capture_output=True, timeout=15)

    def test_checksum_and_rebuild(self):
        data = self.zip.read_bytes()
        # Rebuild from the extracted release's own inputs, never the moving checkout.
        self.assertEqual(self.zip.with_suffix(".sha256").read_text(),
                         hashlib.sha256(data).hexdigest() + "  " + self.zip.name + "\n")
        # The immutable 0.3.2 helper creates only the version subdirectory.
        if self.version == "0.3.2":
            (self.root / "downloads").mkdir()
        self.run_local("clients/deepseek_release.py")
        self.assertEqual((self.root / self.directory / self.zip.name).read_bytes(), data)

    def test_remote_bundle(self):
        base = self.root / "harness"
        package = json.loads((base / "package.json").read_text())
        self.assertEqual(package["name"], "dsh-study-ledger")
        self.assertEqual(package["version"], self.version)
        self.assertEqual(json.loads((self.root / "plugin.json").read_text())["version"], self.version)
        registry = json.loads((self.root / "server.json").read_text())
        self.assertEqual(registry["version"], self.version)
        self.assertEqual(registry["remotes"], [{"type": "streamable-http", "url": self.registry}])
        self.assertNotIn("scripts", package)
        self.assertNotIn("dependencies", package)
        patch = base / package["dsh"]["bundle"]["patch"]
        self.assertEqual(json.loads(patch.read_text()), [{"insert": [{
            "name": "@deepseek-ai/dsh-mcp-client", "id": "mcp-study-ledger",
            "config": {"transport": "streamable-http", "serverName": "study-ledger",
                       "url": self.endpoint}}]}])

    def test_local_overlay_and_stdio(self):
        patch = self.run_local("clients/deepseek_release.py", "--local-patch")
        config = json.loads(patch.stdout)[0]["insert"][0]["config"]
        self.assertEqual(config["transport"], "stdio")
        self.assertEqual(config["args"], [str(self.root.resolve() / "server.py")])
        frames = [json.dumps({"jsonrpc": "2.0", "id": i, "method": method})
                  for i, method in enumerate(("server/discover", "tools/list", "ping"))]
        proc = subprocess.run([config["command"], *config["args"]], cwd=self.root.parent,
                              input="\n".join(frames) + "\n", text=True, capture_output=True,
                              check=True, timeout=10)
        info, listing, pong = [json.loads(line)["result"] for line in proc.stdout.splitlines()]
        self.assertIn("tools", info["capabilities"])
        self.assertEqual(listing["tools"], json.loads((self.root / "tools.json").read_text()))
        self.assertEqual(pong, {})

    def test_extracted_python_host(self):
        self.run_local("-m", "unittest", "discover", "-s", "tests", "-v")


class MeasuredReleaseTests(ReleaseTests):
    version = "0.3.2"
    directory = Path("downloads/0.3.2")
    endpoint = GATEWAY + "deepseek"
    registry = GATEWAY + "registry"
    digest = "0e89edad0c3a7cd22cd017df68cd999a7e2f450af58f96e057e971d59abe5d84"

    def test_source_overlay_matches_archive(self):
        patch = self.root / "harness/cordis.patch.yml"
        self.assertEqual(release.overlay(measured=True), json.loads(patch.read_text()))
