"""Offline checks for the agent guide in the repository and extracted kit."""
import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "api-kit" if (ROOT / "api-kit").is_dir() else ROOT


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.doc = read(KIT / "plugin-discovery.json")
        self.plugin = self.doc["plugin"]

    def test_guide_kit_and_plugin_identity(self):
        guide = (KIT / "AGENTS.md").read_text(encoding="utf-8")
        readme = (ROOT / ("CHECKS.md" if KIT != ROOT else "README.md")).read_text(encoding="utf-8")
        self.assertIn("API Kit " + self.doc["kit_version"], readme)
        if KIT == ROOT:
            self.assertEqual((ROOT / "VERSION").read_text().strip(), self.doc["kit_version"])
        p = self.plugin
        self.assertEqual(p["name"], "study-ledger")
        self.assertEqual(p["endpoint"], {"transport": "streamable-http", "authentication": "none",
                                         "url": "https://study-ledger-research.pages.dev/mcp"})
        self.assertIn(p["endpoint"]["url"], guide)
        self.assertIn(p["endpoint"]["url"], readme)
        self.assertEqual(self.doc["access"], {"read_only": True, "public_metadata_only": True,
                                               "write": False, "oauth": False, "file_contents": False})
        for item in (p, self.doc["legacy"]):
            self.assertEqual(item["registry"], "https://registry.modelcontextprotocol.io/v0.1/servers/"
                             "io.github.Johnetordoff%2F" + item["name"] + "/versions/latest")
            self.assertIn(item["registry"], guide)
        self.assertEqual(set(p["tools"]), {"osf_search", "osf_fetch", "osf_files",
                                           "osf_contributors", "osf_compare"})
        self.assertEqual(set(self.doc["legacy"]["tools"]), set(p["tools"]) - {"osf_compare"})
        self.assertEqual(p["sample"], {"name": "osf_compare",
                                       "arguments": {"registration": "h79ws", "preprint": "kqxy8_v1"}})

    def test_pinned_archives(self):
        p = self.plugin
        self.assertRegex(p["source_revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(set(p["downloads"]), {"chatgpt", "claude"})
        for client, asset in p["downloads"].items():
            file = "study-ledger-" + client + ".zip"
            self.assertEqual(asset["url"], "https://raw.githubusercontent.com/Johnetordoff/osf-open/"
                             + p["source_revision"] + "/study-ledger/downloads/" + file)
            self.assertRegex(asset["sha256"], r"^[0-9a-f]{64}$")
            if KIT == ROOT:
                continue
            package = ROOT / "study-ledger" / "downloads" / file
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), asset["sha256"])
            with ZipFile(package) as z:
                # The historical Claude build had its own packaging patch.
                plugin_file = "plugin.json" if client == "chatgpt" else ".claude-plugin/plugin.json"
                plugin = json.loads(z.read(plugin_file))
                self.assertEqual(plugin["name"], p["name"])
                self.assertEqual(plugin["version"], p["version"] if client == "chatgpt" else "0.3.1")
                manifest = "mcp.json" if client == "chatgpt" else ".mcp.json"
                server = json.loads(z.read(manifest))["mcpServers"]["study-ledger"]
                self.assertEqual(server["url"], p["endpoint"]["url"])
        if KIT != ROOT:
            # Validate the exact historical release described in the immutable kit.
            pinned = read(ROOT / "study-ledger/releases/0.3.0/server.json")
            active = read(ROOT / "study-ledger/server.json")
            self.assertEqual(active, read(ROOT / "study-ledger/releases/0.3.2/server.json"))
            self.assertEqual(active["version"], read(ROOT / "study-ledger/plugin.json")["version"])
            self.assertEqual(pinned["version"], p["version"])
            self.assertEqual(pinned["remotes"], [{"type": p["endpoint"]["transport"],
                                                  "url": p["endpoint"]["url"]}])

    @unittest.skipIf(KIT == ROOT, "The standalone kit does not bundle marketplace sources")
    def test_repository_manifests(self):
        # The marketplace can advance independently of the kit's pinned downloads.
        p = self.plugin
        for path, item in [(ROOT / "study-ledger", p), (ROOT, self.doc["legacy"])]:
            self.assertEqual([t["name"] for t in read(path / "tools.json")], item["tools"])
            self.assertEqual(read(path / "plugin.json")["name"], item["name"])
        # The kit points to the registered download. The checkout can be ahead of it.
        self.assertEqual(read(ROOT / "server.json")["version"], self.doc["legacy"]["version"])
        # The packages use the measured routes of the pinned release. Their guides and listings can be newer.
        plugins = ROOT / "plugins"
        packages = {".claude-plugin": read(plugins / "study-ledger-claude/.claude-plugin/plugin.json"),
                    ".agents/plugins": read(plugins / "study-ledger-codex/plugin.json")}
        self.assertEqual({m["name"] for m in packages.values()}, {read(ROOT / "study-ledger/plugin.json")["name"]})
        self.assertEqual(len({m["version"] for m in packages.values()}), 1)
        with ZipFile(ROOT / "study-ledger/downloads/0.3.2/study-ledger-claude-code.zip") as z:
            self.assertEqual(read(plugins / "study-ledger-claude/.mcp.json"), json.loads(z.read(".mcp.json")))
        self.assertEqual(read(plugins / "study-ledger-codex/mcp.json"), read(ROOT / "study-ledger/mcp.json"))
        for folder in (".agents/plugins", ".claude-plugin"):
            market = read(ROOT / folder / "marketplace.json")
            entries = [item for item in market["plugins"]
                       if item["name"] + "@" + market["name"] == p["marketplace"]["plugin"]]
            self.assertEqual(len(entries), 1)
            if folder == ".claude-plugin":
                self.assertEqual(entries[0]["version"], packages[folder]["version"])
                self.assertEqual(entries[0]["source"], "./plugins/study-ledger-claude")
            else:
                self.assertEqual(entries[0]["source"], {"source": "local", "path": "./plugins/study-ledger-codex"})
