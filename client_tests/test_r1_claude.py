"""Check the hosted R1 Finder package for Claude without network calls."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/r1-finder-claude"
NAME = "finder-for-r1-universities"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class R1ClaudePackage(unittest.TestCase):
    def test_catalog_matches_manifest(self):
        manifest = read(PACKAGE / ".claude-plugin/plugin.json")
        entry, = [p for p in read(ROOT / ".claude-plugin/marketplace.json")["plugins"] if p["name"] == NAME]
        self.assertEqual(entry, {**{k: manifest[k] for k in ("name", "description", "version")},
                                 "source": "./plugins/r1-finder-claude"})

    def test_endpoint_is_the_live_checked_route(self):
        servers = read(PACKAGE / ".mcp.json")["mcpServers"]
        case, = [c for c in read(ROOT / "analytics/finder_cases/campus.json") if c["key"] == "r1-all"]
        # Exact match also guards against embedded credentials or identifiers.
        self.assertEqual(servers, {NAME: {"type": "http", "url": case["url"]}})
        manifest = read(PACKAGE / ".claude-plugin/plugin.json")
        self.assertEqual(manifest["network"]["hosts"], [urlsplit(case["url"]).hostname])

    def test_guides(self):
        skill = (PACKAGE / "skills" / NAME / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: " + NAME + "\n"))
        self.assertEqual(set(re.findall(r"\br1_\w+", skill)), {"r1_campuses", "r1_search", "r1_record"})
        guide = (PACKAGE / "README.md").read_text(encoding="utf-8")
        footer = read(ROOT / "docs/finders/footer.json")["en"]
        self.assertTrue(guide.rstrip().endswith("\n\n---\n\n" + footer))


if __name__ == "__main__":
    unittest.main()
