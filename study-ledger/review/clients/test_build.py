"""Offline release checks against actual packaged runtime bytes."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import build


class Verify(unittest.TestCase):
    def test_reproducible_and_functional(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "a"
            self.assertEqual(build.build(out), build.build(Path(tmp) / "b"))
            for client, member in build.CONFIG.items():
                with self.subTest(client=client):
                    name = out / f"{build.NAME}-{client}.zip"
                    with ZipFile(name) as archive:
                        self.assertEqual(build.validate(client, archive.read(member)), build.endpoint(client))
                        skill = archive.read("skills/review-study/SKILL.md")
                        self.assertIn(build.HOME.encode(), skill)
                        self.assertNotIn(b"node review/cli.mjs", skill)
                        self.assertEqual(archive.read("assets/icon.png"), archive.read("assets/icon-dark.png"))
                        self.assertNotIn(b"X-Analytics-Installation", archive.read(member))
                        self.assertIn(b"study-ledger/gateway-v1", archive.read("Publishing-Gateway.html"))
                        self.assertIn(b"OpenAIRE", archive.read("review/INSTITUTIONS.md"))
                        target = Path(tmp) / client
                        archive.extractall(target)
                    cmd = ["node", "review/cli.mjs", "cases.json"]
                    routes = json.loads(subprocess.check_output(["node", "review/cli.mjs", "--institutions", "NYU"], cwd=target))
                    self.assertEqual(routes[0]["id"], "054")
                    data = json.loads(subprocess.check_output([*cmd, "--json"], cwd=target))
                    self.assertEqual(data["version"], build.VERSION)
                    self.assertEqual(len(data["results"]), 2)
                    rows = data["results"][0]["comparisons"]
                    self.assertEqual([r["status"] for r in rows], ["different"] * 4)
                    self.assertIn(b"Protocol A, p. 2", subprocess.check_output(cmd, cwd=target))

    def test_reject_retargeted_and_mixed_platform_configs(self):
        for client, member in build.CONFIG.items():
            with self.subTest(client=client):
                raw = build.encoded(build.manifests(client)[member])
                with self.assertRaises(ValueError):
                    build.validate(client, raw.replace(build.endpoint(client).encode(), b"https://example.org/mcp"))
                with self.assertRaises(ValueError):
                    build.validate(client, raw.replace(b"{", b'{"command":"node",', 1))

    def test_fresh_directories_only(self):
        with self.assertRaises(ValueError):
            build.build(build.ROOT / "downloads" / "unpublished")
        with TemporaryDirectory() as tmp:
            (Path(tmp) / "existing").touch()
            with self.assertRaises(ValueError):
                build.build(tmp)


if __name__ == "__main__":
    unittest.main()
