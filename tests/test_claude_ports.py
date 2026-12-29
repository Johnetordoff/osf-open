"""Check the generated Claude editions offline."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from scripts import claude_ports
from scripts.listing import MAX_TOOL_NAME, tool_name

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
        titles = json.loads((ROOT / "plugin-index/titles.json").read_text(encoding="utf-8"))
        for item in claude_ports.load():
            self.assertEqual(item["title"], titles[item["name"]])
        for entry in claude_ports.catalog_entries():
            self.assertIn(entry, market)
            target = entry["source"].replace("./", "../../", 1)
            self.assertEqual(guide.count(f"[{titles[entry['name']]}]({target}/README.md)"), 1)
            self.assertIn(entry["description"], guide)

    def test_packages(self):
        for item in claude_ports.load():
            with self.subTest(item["name"]):
                folder = claude_ports.OUTPUT / item["name"]
                config = json.loads((folder / ".mcp.json").read_text())["mcpServers"]
                self.assertEqual(list(config), [claude_ports.key(item)])
                for tool in (item[k] for k in ("search", "lookup") if k in item):
                    # Claude leaves out a tool with a longer name, so the plugin would do nothing.
                    self.assertLessEqual(len(tool_name(item["name"], *config, tool)), MAX_TOOL_NAME)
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
            if "url" in item:
                continue
            with self.subTest(item["name"]):
                folder = claude_ports.OUTPUT / item["name"]
                command = claude_ports.server(item)
                args = [a.replace("${CLAUDE_PLUGIN_ROOT}", str(folder)) for a in command["args"]]
                reply = subprocess.run([command["command"], *args], input=listing, capture_output=True,
                                       text=True, timeout=15, check=True, cwd=ROOT.parent).stdout
                self.assertEqual([t["name"] for t in json.loads(reply)["result"]["tools"]],
                                 [item["search"], item["lookup"]])

    def test_repository_finders_search_and_look_up_a_simulated_record(self):
        def simulate(item):
            folder = claude_ports.OUTPUT / item["name"]
            row, = json.loads((folder / "data/sources.json").read_text(encoding="utf-8"))
            calls = [(item["search"], {"query": item["example"], "limit": 1}),
                     (item["lookup"], {"id": "10.1234/demo" if row["route"] == "DataCite" else "W1234"})]
            reply = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "university/fixture.py"), str(folder / "runtime.py")],
                input="".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                          "params": {"name": name, "arguments": args}}) + "\n"
                              for i, (name, args) in enumerate(calls)),
                capture_output=True, text=True, timeout=20, check=True, env={**os.environ, "FIXTURE_SOURCE": row["id"]})
            return folder, row, [json.loads(line)["result"]["structuredContent"] for line in reply.stdout.splitlines()]

        items = [item for item in claude_ports.load() if item.get("builder") == "university"]
        # Each server is a process of its own. The fixture simulates the pause between its two calls.
        with ThreadPoolExecutor(8) as pool:
            for item, (folder, row, (found, checked)) in zip(items, pool.map(simulate, items), strict=True):
                with self.subTest(item["name"]):
                    self.assertEqual(found["records"], [checked["record"]])
                    self.assertEqual(checked["repository"], row["name"])
                    manifest = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
                    self.assertEqual(manifest["network"], {"hosts": [f"api.{row['route'].lower()}.org"]})
