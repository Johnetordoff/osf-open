"""Check every ChatGPT and Codex listing against the shared product names."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class OpenAIDisplayNames(unittest.TestCase):
    def test_all_listings_have_the_reviewed_title(self):
        titles = read("plugin-index/titles.json")
        for folder, label in [(".", "OSF Open Plugins"), ("study-ledger", "Study Ledger")]:
            root = Path(folder)
            market = read(root / ".agents/plugins/marketplace.json")
            self.assertEqual(market["interface"]["displayName"], label)
            self.assertTrue(market["plugins"])
            for entry in market["plugins"]:
                with self.subTest(market=label, plugin=entry["name"]):
                    manifest = read(root / entry["source"]["path"] / "plugin.json")
                    self.assertEqual(manifest["name"], entry["name"])
                    ui = manifest["extensions"]["com.openai"]["interface"]
                    self.assertEqual(ui["displayName"], titles[entry["name"]])
                    self.assertNotEqual(ui["displayName"], entry["name"])

    def test_registry_titles_match_the_openai_listings(self):
        titles = read("plugin-index/titles.json")
        for root in (Path("."), Path("study-ledger")):
            plugin = read(root / "plugin.json")
            expected = titles[plugin["name"]]
            self.assertEqual(plugin["extensions"]["com.openai"]["interface"]["displayName"], expected)
            self.assertEqual(read(root / "server.json")["title"], expected)
