"""Check the generated Claude editions offline."""
import json
from pathlib import Path
import subprocess
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from scripts import claude_ports

ROOT = Path(__file__).resolve().parents[1]
NOTICE = json.loads((ROOT / "docs/finders/footer.json").read_text(encoding="utf-8"))["en"]


class ClaudePorts(TestCase):
    def test_generated_files_match_checkout(self):
        with patch("sys.argv", ["claude_ports.py", "--check"]):
            claude_ports.main()

    def test_marketplace_lists_each_edition_once(self):
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        names = [p["name"] for p in market]
        self.assertEqual(len(names), len(set(names)))
        guide = (ROOT / "docs/plugins/CLAUDE-EDITIONS.md").read_text(encoding="utf-8")
        for entry in claude_ports.catalog_entries():
            self.assertIn(entry, market)
            self.assertIn(f"[`{entry['name']}`]", guide)
            self.assertIn(entry["description"], guide)

    def test_packages(self):
        for item in claude_ports.load():
            with self.subTest(item["name"]):
                folder = claude_ports.OUTPUT / item["name"]
                config = json.loads((folder / ".mcp.json").read_text())["mcpServers"]
                self.assertEqual(list(config), [item["name"]])
                self.assertTrue((folder / "README.md").read_text(encoding="utf-8").endswith("\n\n---\n\n" + NOTICE + "\n"))
                if "url" in item:
                    url = urlsplit(item["url"])
                    self.assertEqual(url.scheme, "https")
                    self.assertTrue(url.hostname.endswith(".johnetordoff.chatgpt.site"))
                    # The R1 service is packaged separately.
                    self.assertNotEqual(url.hostname, "r1-research-finder.johnetordoff.chatgpt.site")

    def test_local_servers_start_from_their_own_folder(self):
        listing = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        for item in claude_ports.load():
            if "profile" not in item:
                continue
            with self.subTest(item["name"]):
                folder = claude_ports.OUTPUT / item["name"]
                command = claude_ports.server(item)
                args = [a.replace("${CLAUDE_PLUGIN_ROOT}", str(folder)) for a in command["args"]]
                reply = subprocess.run([command["command"], *args], input=listing, capture_output=True,
                                       text=True, timeout=15, check=True, cwd=ROOT.parent).stdout
                self.assertEqual([t["name"] for t in json.loads(reply)["result"]["tools"]],
                                 [item["search"], item["lookup"]])
