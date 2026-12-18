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


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.zip = release.ROOT / "downloads" / (release.NAME + ".zip")
        base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="ledger test ")))
        self.root = base / release.NAME
        with ZipFile(self.zip) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), {release.NAME + "/" + f for f in (
                *release.FILES, "README.md", "harness/cordis.patch.yml",
                "harness/package.json", "harness/LICENSE")})
            archive.extractall(base)

    def run_local(self, *args):
        return subprocess.run([sys.executable, "-E", "-B", "-S", *args], cwd=self.root,
                              check=True, capture_output=True, timeout=15)

    def test_checksum_and_rebuild(self):
        data = self.zip.read_bytes()
        self.assertEqual(release.archive(), data)
        self.assertEqual(self.zip.with_suffix(".sha256").read_text(),
                         hashlib.sha256(data).hexdigest() + "  " + self.zip.name + "\n")
        self.run_local("clients/deepseek_release.py")
        self.assertEqual((self.root / "downloads" / self.zip.name).read_bytes(), data)

    def test_remote_bundle(self):
        base = self.root / "harness"
        package = json.loads((base / "package.json").read_text())
        self.assertEqual(package["name"], "dsh-study-ledger")
        self.assertNotIn("scripts", package)
        self.assertNotIn("dependencies", package)
        patch = base / package["dsh"]["bundle"]["patch"]
        self.assertEqual(json.loads(patch.read_text()), [{"insert": [{
            "name": "@deepseek-ai/dsh-mcp-client", "id": "mcp-study-ledger",
            "config": {"transport": "streamable-http", "serverName": "study-ledger",
                       "url": "https://study-ledger-research.pages.dev/mcp"}}]}])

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
