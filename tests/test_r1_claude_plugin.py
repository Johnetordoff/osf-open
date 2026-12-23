"""Offline checks for the Claude package of the hosted R1 Finder."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = "finder-for-r1-universities"
PLUGIN = ROOT / "plugins" / NAME
URL = "https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp"


@unittest.skipUnless(PLUGIN.is_dir(), "The standalone kit does not bundle marketplace sources")
class R1ClaudePluginTests(unittest.TestCase):
    def test_connection_is_the_public_endpoint_without_credentials(self):
        config = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(config, {"mcpServers": {NAME: {"type": "http", "url": URL}}})

    def test_catalogs(self):
        meta = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        entries = [p for p in market["plugins"] if p["name"] == NAME]
        self.assertEqual(entries, [{"name": NAME, "source": "./plugins/" + NAME,
                                    "description": meta["description"], "version": meta["version"]}])
        # Codex needs its own qualified package, so this one stays out of that catalog.
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        self.assertNotIn(NAME, [p["name"] for p in codex["plugins"]])

    def test_skill_names_every_tool(self):
        skill = (PLUGIN / "skills" / NAME / "SKILL.md").read_text(encoding="utf-8")
        for tool in ("r1_campuses", "r1_search", "r1_record"):
            self.assertIn(f"`{tool}`", skill)


if __name__ == "__main__":
    unittest.main()
