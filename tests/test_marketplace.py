"""Guard both marketplace generators against losing listings or overwriting unrelated files."""
import json
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import (claude_icons, marketplace, openai_marketplace, r1_campuses, r1_direct, r1_repositories,
                     repository_finders, study_ledger)


class MarketplaceTests(TestCase):
    def test_claude_display_names_match_reviewed_titles(self):
        root = repository_finders.ROOT
        titles = json.loads((root / "plugin-index/titles.json").read_text(encoding="utf-8"))
        for catalog, names in ((marketplace.CATALOG, titles),
                               (root / "study-ledger/.claude-plugin/marketplace.json", ["study-ledger"])):
            entries = json.loads(catalog.read_text(encoding="utf-8"))["plugins"]
            self.assertCountEqual((e["name"] for e in entries), names)
            for entry in entries:
                with self.subTest(catalog=catalog, plugin=entry["name"]):
                    self.assertEqual(entry["displayName"], titles[entry["name"]])
                    if isinstance(entry["source"], str):
                        path = catalog.parent.parent / entry["source"] / ".claude-plugin/plugin.json"
                        manifest = json.loads(path.read_text(encoding="utf-8"))
                        self.assertEqual(manifest["name"], entry["name"])
                        self.assertEqual(manifest["displayName"], entry["displayName"])

    def test_catalogs_and_portable_files_match_checkout(self):
        for module in marketplace, openai_marketplace, study_ledger:
            with self.subTest(module=module.__name__), patch("sys.argv", [module.__file__, "--check"]):
                module.main()

    def test_r1_finder_is_a_claude_package_for_the_hosted_server(self):
        name = "finder-for-r1-universities"
        entry, = [e for e in repository_finders.catalog_entries(claude=True) if e["name"] == name]
        self.assertNotIn(name, [e["name"] for e in repository_finders.catalog_entries()])
        config = json.loads((repository_finders.ROOT / entry["source"] / ".mcp.json").read_text())
        self.assertEqual(config, {"mcpServers": {"r1-universities": {
            "type": "http", "url": "https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp"}}})

    def test_each_r1_campus_has_one_plugin_and_its_own_endpoint(self):
        campuses = [e for e in repository_finders.r1_entries() if "/r1-campuses/" in e["source"]]
        site = "https://r1-research-finder.johnetordoff.chatgpt.site/campus/"
        keys = []
        for entry in campuses:
            with self.subTest(plugin=entry["name"]):
                root = repository_finders.ROOT / entry["source"]
                self.assertEqual(root.name, entry["name"])
                (server, config), = json.loads((root / ".mcp.json").read_text())["mcpServers"].items()
                key = server.removeprefix("r1-")
                keys.append(key)
                self.assertEqual(config, {"type": "http", "url": site + key + "/mcp"})
                skill = (root / "skills/r1-campus-research/SKILL.md").read_text()
                self.assertIn(f"directory entry {key} ", skill)
        self.assertEqual(sorted(keys), [f"{n:03}" for n in range(1, 188)])
        names = [entry["name"] for entry in repository_finders.catalog_entries(claude=True)]
        self.assertEqual(len(names), len(set(names)))

    def test_campus_guides_and_manifests_match_the_builder(self):
        with patch("sys.argv", ["r1_campuses.py", "--check"]):
            r1_campuses.main()

    def test_the_directory_names_every_finder_made_for_one_repository(self):
        root = repository_finders.ROOT / "plugins"
        rows = [row for part in sorted((root / "finder-for-university-repositories/data").glob("*.json"))
                for row in json.loads(part.read_text(encoding="utf-8"))]
        named = {row["slug"]: row for row in rows if row["slug"]}
        for path in [*root.glob("r1-repositories/*/data/sources.json"), *root.glob("claude/*/data/sources.json")]:
            finder, = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(finder["slug"]):
                self.assertEqual(finder["slug"], path.parent.parent.name)
                self.assertIn(finder["slug"], named)
                if finder["id"] != "uva.libra":  # The directory asks LibraData's own server. Its plugin asks DataCite.
                    self.assertEqual([named[finder["slug"]][k] for k in ("id", "route")], [finder[k] for k in ("id", "route")])
        guide = (root / "finder-for-university-repositories/README.md").read_text(encoding="utf-8")
        likely = sum(row["scope"] == "University likely" for row in rows)
        self.assertIn(f"has {len(rows):,} entries. Of these, {likely:,} are likely linked to a university", guide)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))

    def test_r1_repository_finders_match_the_builder(self):
        with patch("builtins.print"):
            self.assertEqual(r1_repositories.stale(), [])
        root = r1_repositories.OUTPUT
        listed = {e["source"] for e in repository_finders.r1_entries() if "/r1-repositories/" in e["source"]}
        self.assertEqual(listed, {f"./plugins/r1-repositories/finder-for-{s}" for s in r1_repositories.slugs()})
        for guide in root.glob("*/README.md"):
            # The builder once named a local artwork path as the metadata provider.
            self.assertRegex(guide.read_text(encoding="utf-8"), "record IDs go to (OpenAlex|DataCite), which")

    def test_openai_catalog_waits_for_icon_approval(self):
        def listed():
            catalog = json.loads(openai_marketplace.generate()[openai_marketplace.CATALOG])
            return {p["name"] for p in catalog["plugins"]}
        slugs = r1_repositories.portable()
        names = {"finder-for-" + slug for slug in slugs}
        for slug in slugs:
            self.assertTrue((r1_repositories.OUTPUT / f"finder-for-{slug}/mcp.json").is_file())
        with patch.object(openai_marketplace, "branded", lambda slug: False):
            self.assertFalse(names & listed())
        with patch.object(openai_marketplace, "branded", lambda slug: slug == slugs[0]):
            self.assertEqual(names & listed(), {"finder-for-" + slugs[0]})

    def test_packaged_r1_repository_servers_start(self):
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        for slug in r1_repositories.slugs():
            with self.subTest(slug=slug):
                server = r1_repositories.OUTPUT / f"finder-for-{slug}/runtime.py"
                done = subprocess.run([sys.executable, "-I", "-B", server], input=request, text=True, capture_output=True,
                                      timeout=20)
                self.assertEqual(done.returncode, 0, done.stderr)
                prefix = slug.replace("-", "_")
                self.assertEqual([t["name"] for t in json.loads(done.stdout)["result"]["tools"]],
                                 [prefix + "_search", prefix + "_record"])

    def test_direct_r1_finders_match_their_source_and_start(self):
        self.assertEqual(r1_direct.stale(), [])
        listed = {e["name"]: e for e in repository_finders.r1_entries() if "/r1-direct/" in e["source"]}
        self.assertEqual(sorted(listed), sorted(r1_direct.names()))
        catalog = json.loads(openai_marketplace.generate()[openai_marketplace.CATALOG])
        for_codex = {p["name"] for p in catalog["plugins"]} & listed.keys()
        self.assertEqual(for_codex, {name for name in listed if r1_direct.branded(name)})
        calls = "".join(json.dumps({"jsonrpc": "2.0", "id": n, **call}) + "\n" for n, call in enumerate((
            {"method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                                "clientInfo": {"name": "test", "version": "1"}}},
            {"method": "tools/list"}), 1))
        campuses = r1_direct.campuses()
        for key, name, _ in r1_direct.PLUGINS:
            with self.subTest(plugin=name):
                self.assertNotIn("pending", listed[name]["description"].lower())
                folder = r1_direct.OUTPUT / name
                self.assertEqual([c["key"] for c in json.loads((folder / "campuses.json").read_text())], [key])
                done = subprocess.run([sys.executable, "-B", folder / "finders.py", key], input=calls, text=True,
                                      capture_output=True, timeout=20, cwd=self.root)
                self.assertEqual(done.returncode, 0, done.stderr)
                replies = {r["id"]: r["result"] for r in map(json.loads, done.stdout.splitlines())}
                tool = campuses[key]["id"]
                self.assertEqual([t["name"] for t in replies[2]["tools"]], [tool + "_search", tool + "_record"])

    def test_every_claude_plugin_in_this_checkout_has_a_current_icon(self):
        self.assertEqual(claude_icons.stale(), [])
        catalog = json.loads((repository_finders.ROOT / ".claude-plugin/marketplace.json").read_text())
        drawn = {name for name, _, _ in claude_icons.icons()}
        # Study Ledger Review has the owl alone.
        self.assertEqual({p["name"] for p in catalog["plugins"]} - drawn, {"study-ledger-review"})

    def test_an_icon_is_the_same_everywhere_it_is_shown(self):
        root = repository_finders.ROOT
        for name, folder, svg in claude_icons.icons():
            if svg is None or not (folder / "assets").is_dir():
                continue
            with self.subTest(name):
                places = claude_icons.places(name, folder, svg)
                self.assertEqual(places[-2:], [folder / "assets/icon.png", folder / "assets/icon-dark.png"])
                self.assertEqual(len({path.read_bytes() for path in places}), 1)
        for source, copies in (("assets", ("osf-open/.claude-plugin", "osf-open-chat/assets")),
                               ("study-ledger/assets", ("study-ledger-claude/.claude-plugin", "study-ledger-codex/assets"))):
            for copy in copies:
                self.assertEqual((root / source / "icon.png").read_bytes(), (root / "plugins" / copy / "icon.png").read_bytes())

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.plugin = self.root / "plugin"
        self.plugin.mkdir()
        self.manifest = self.plugin / "plugin.json"
        self.catalog = self.root / "catalog.json"

    def sync(self, *args):
        files = {self.manifest: b"manifest", self.catalog: b"catalog"}
        with patch.object(repository_finders, "ROOT", self.root), patch("sys.argv", ["build.py", *args]):
            repository_finders.marketplace_main("test", self.plugin, lambda: files)

    def test_check_never_writes_and_regeneration_repairs_drift(self):
        self.manifest.write_bytes(b"stale")
        with self.assertRaisesRegex(SystemExit, "Stale"):
            self.sync("--check")
        self.assertEqual(self.manifest.read_bytes(), b"stale")
        self.assertFalse(self.catalog.exists())
        self.sync()
        self.sync("--check")
        self.assertEqual(self.manifest.read_bytes(), b"manifest")
        self.assertEqual(self.catalog.read_bytes(), b"catalog")

    def test_extra_file_blocks_regeneration(self):
        (self.plugin / "unknown.txt").touch()
        with self.assertRaisesRegex(SystemExit, "Unexpected"):
            self.sync()
        self.assertFalse(self.manifest.exists())

    def test_symlinks_block_regeneration_before_any_write(self):
        other = self.root / "other"
        other.write_bytes(b"original")
        for path in self.catalog, self.manifest, self.plugin / "extra":
            with self.subTest(path=path):
                try:
                    path.symlink_to(other)
                except (NotImplementedError, PermissionError):
                    self.skipTest("Creating symlinks is unavailable on this system.")
                with self.assertRaisesRegex(SystemExit, "Unexpected"):
                    self.sync()
                path.unlink()
                self.assertEqual(other.read_bytes(), b"original")
                self.assertFalse(self.manifest.exists())
                self.assertFalse(self.catalog.exists())
