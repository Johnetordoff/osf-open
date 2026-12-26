"""Offline checks for the generated campus Publishers. No network."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402


class Packages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.out = Path(cls.folder.name) / "r1"
        cls.plugins = build.generate(cls.out)

    def test_all_187_are_separate_and_keep_existing_identities(self):
        names = [m["name"] for m in self.plugins]
        self.assertEqual(len(set(names)), 187)
        self.assertTrue(all(n.startswith("publisher-for-") and len(n) <= 60 for n in names))
        self.assertFalse(set(names) & {"publisher-for-" + p for p in
                                       ("osf-preprints", "osf-registrations", "zenodo", "harvard-dataverse", "figshare")})
        finders = {r["slug"].removeprefix("finder-for-") for r in build.finder_rows()}
        self.assertEqual({n.removeprefix("publisher-for-") for n in names}, finders)

    def test_claude_and_openai_use_the_same_publisher_titles(self):
        catalog = json.loads((self.out / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertCountEqual([p["name"] for p in catalog["plugins"]], [p["name"] for p in self.plugins])
        for entry in catalog["plugins"]:
            with self.subTest(plugin=entry["name"]):
                root = self.out / entry["source"]
                claude = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
                portable = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
                title = portable["extensions"]["com.openai"]["interface"]["displayName"]
                self.assertTrue(title.startswith("Publisher for "))
                self.assertEqual(claude["displayName"], title)
                self.assertEqual(entry["displayName"], title)

    def test_published_counts_match_the_data(self):
        campuses = [r["campus"] for r in build.rows()]
        classes = [[d["class"] for d in c["destinations"]] for c in campuses]
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        survey = (HERE / "SURVEY.md").read_text(encoding="utf-8")
        for kind, label, short in (("api", "Authenticated API", "Authenticated API"),
                                   ("mediated", "Institutional or mediated", "Institutional or mediated"),
                                   ("manual", "Manual submission", "Manual submission"), ("unverified", "Unverified", "Unverified")):
            total = sum(row.count(kind) for row in classes)
            self.assertRegex(readme, rf"\| {label} \| .* \| {total} \|")
            self.assertRegex(survey, rf"\| {short} \| {total} \| \d+ \|")
        self.assertIn(f"{sum('api' in row for row in classes)} have at least one", readme)
        self.assertTrue(all(c["name"] in survey for c in campuses))

    def test_each_package_holds_one_campus_and_no_live_access(self):
        for m in self.plugins:
            root = self.out / "plugins" / m["name"]
            with self.subTest(m["name"]):
                routes = json.loads((root / "scripts/deposit/routes.json").read_text(encoding="utf-8"))
                self.assertEqual(len(routes["campuses"]), 1)
                self.assertEqual(json.loads((root / "scripts/deposit/qualification.json").read_text())["origins"], {})
                skill = (root / f"skills/{m['name']}/SKILL.md").read_text(encoding="utf-8")
                for d in routes["campuses"][0]["destinations"]:
                    self.assertIn(d["id"], skill)
                self.assertFalse((root / "mcp.json").exists() or (root / ".mcp.json").exists())
                text = json.dumps(json.loads((root / "plugin.json").read_text(encoding="utf-8")))
                self.assertNotIn("@", text)

    def test_packages_run_alone(self):
        for name in ("publisher-for-yale-university", "publisher-for-university-of-california-berkeley", self.plugins[0]["name"]):
            root = self.out / "plugins" / name
            if not root.exists():
                root = self.out / "plugins" / self.plugins[-1]["name"]
            with self.subTest(root.name), tempfile.TemporaryDirectory() as work:
                run = lambda *args: subprocess.run(  # noqa: E731
                    [sys.executable, "-B", str(root / "scripts/publish.py"), "--lang", "fr", *args], cwd=work,
                    capture_output=True, text=True, timeout=30, env={"PATH": os.environ["PATH"], "PYTHONUTF8": "1"})
                found = run("find")
                self.assertEqual(found.returncode, 0, found.stderr)
                ident = found.stdout.split()[0]
                self.assertEqual(run("new", ident, "--out", "packet.json").returncode, 0)
                checked = run("check", "packet.json")
                self.assertEqual(checked.returncode, 1)
                self.assertIn("Manquant", checked.stdout)


if __name__ == "__main__":
    unittest.main()
