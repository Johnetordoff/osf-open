"""Offline contract for immutable downloads and the 0.3.2 rebuild recipe."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
VERSION = "0.3.2"
SHARED = "https://study-ledger-research.pages.dev/mcp"
GATEWAY = "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/"


class ArchiveTests(unittest.TestCase):
    def test_versioned_build_matches_each_tracked_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            subprocess.run([sys.executable, "-I", "-B", ROOT / "releases" / VERSION / "rebuild.py",
                            "--out", out], cwd=out, capture_output=True, check=True, timeout=15)
            expected = {f"study-ledger-{name}.zip"
                        for name in ("chatgpt", "claude", "claude-code", "deepseek")}
            self.assertEqual({p.name for p in out.glob("*.zip")}, expected)
            for name in sorted(expected | {"SHA256SUMS", "study-ledger-deepseek.sha256"}):
                with self.subTest(file=name):
                    self.assertEqual((out / name).read_bytes(), (DOWNLOADS / VERSION / name).read_bytes())

    def test_historical_and_measured_import_routes(self):
        cases = [
            (DOWNLOADS, "chatgpt", "0.3.0", SHARED),
            (DOWNLOADS, "claude", "0.3.1", SHARED),
            *((DOWNLOADS / VERSION, platform, VERSION, GATEWAY + platform)
              for platform in ("chatgpt", "claude", "claude-code")),
        ]
        for directory, platform, version, endpoint in cases:
            with self.subTest(platform=platform, version=version):
                path = directory / f"study-ledger-{platform}.zip"
                checksum = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertIn(f"{checksum}  {path.name}", (directory / "SHA256SUMS").read_text().splitlines())
                with ZipFile(path) as package:
                    self.assertIsNone(package.testzip())
                    if platform == "chatgpt":
                        manifest = json.loads(package.read("plugin.json"))
                        config = json.loads(package.read("mcp.json"))
                        remote = {"type": "streamable-http", "url": endpoint,
                                  "extensions": {"com.openai": {"auth": {"type": "none"}}}}
                    else:
                        manifest = json.loads(package.read(".claude-plugin/plugin.json"))
                        config = json.loads(package.read(".mcp.json"))
                        remote = {"type": "http", "url": endpoint}
                        self.assertEqual(manifest["network"]["hosts"], [urlsplit(endpoint).hostname])
                    self.assertEqual(manifest["name"], "study-ledger")
                    self.assertEqual(manifest["version"], version)
                    self.assertEqual(config["mcpServers"], {"study-ledger": remote})
