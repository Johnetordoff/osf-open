"""Guard both marketplace generators against losing listings or overwriting unrelated files."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import marketplace, openai_marketplace, repository_finders


class MarketplaceTests(TestCase):
    def test_catalogs_and_portable_files_match_checkout(self):
        for module in marketplace, openai_marketplace:
            with self.subTest(module=module.__name__), patch("sys.argv", [module.__file__, "--check"]):
                module.main()

    def test_r1_finder_is_a_claude_package_for_the_hosted_server(self):
        name = "finder-for-r1-universities"
        entry, = [e for e in repository_finders.catalog_entries(claude=True) if e["name"] == name]
        self.assertNotIn(name, [e["name"] for e in repository_finders.catalog_entries()])
        config = json.loads((repository_finders.ROOT / entry["source"] / ".mcp.json").read_text())
        self.assertEqual(config, {"mcpServers": {"r1-universities": {
            "type": "http", "url": "https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp"}}})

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
