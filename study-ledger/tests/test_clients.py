"""Offline installer checks. Each launcher starts the real server from outside the checkout."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class ClientTests(unittest.TestCase):
    def test_marketplaces_resolve_to_the_bundled_plugin(self):
        for host in (".agents/plugins", ".claude-plugin"):
            catalog = read(f"{host}/marketplace.json")
            self.assertEqual(catalog["name"], "study-ledger")
            entry, = catalog["plugins"]
            self.assertEqual(entry["name"], "study-ledger")
            if host == ".agents/plugins":
                self.assertEqual(entry["source"], {"source": "local", "path": "./"})
                self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
            else:
                self.assertEqual(entry["source"], "./")
                self.assertIn("name", catalog["owner"])
        self.assertTrue((ROOT / "skills/review-study/SKILL.md").is_file())

    def check_launch(self, config, directory):
        frames = [
            {"id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "installation-test", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
            {"id": 3, "method": "tools/call", "params": {"name": "osf_search", "arguments": {}}},
        ]
        data = "".join(json.dumps({"jsonrpc": "2.0", **frame}) + "\n" for frame in frames)
        proc = subprocess.run([config["command"], *config["args"]], cwd=directory,
                              input=data, capture_output=True, text=True, timeout=10, check=True)
        ready, tools, invalid = map(json.loads, proc.stdout.splitlines())
        self.assertEqual(ready["result"]["serverInfo"]["version"], read("plugin.json")["version"])
        self.assertEqual(tools["result"]["tools"], read("tools.json"))
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools["result"]["tools"]))
        self.assertEqual(invalid["error"]["code"], -32602)

    def test_codex_remote_configuration(self):
        self.assertEqual(read("plugin.json")["name"], "study-ledger")
        self.assertEqual(read("plugin.json")["version"], "0.3.2")
        self.assertEqual(read("mcp.json")["mcpServers"], {"osf-open": {
            "type": "streamable-http",
            "url": "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/codex",
            "extensions": {"com.openai": {"auth": {"type": "none"}}},
        }})

    def test_local_plugin_variables_resolve_in_installed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            install = Path(tmp) / "Study Ledger"
            install.mkdir()
            for name in ("tools.json", "plugin.json", "server.py", "osf_api.py"):
                shutil.copyfile(ROOT / name, install / name)
            # These legacy local launchers ship separately from the remote client.
            for manifest, variable in [
                (".claude-plugin/plugin.json", "${CLAUDE_PLUGIN_ROOT}"),
                ("gemini-extension.json", "${extensionPath}"),
            ]:
                with self.subTest(manifest=manifest):
                    self.assertEqual(read(manifest)["name"], "study-ledger")
                    self.assertEqual(read(manifest)["version"], "0.3.2")
                    launch = read(manifest)["mcpServers"]["osf-open"]
                    self.assertEqual(launch, {"command": "python3", "args": [variable + "/server.py"]})
                    launch["args"] = [launch["args"][0].replace(variable, str(install))]
                    self.check_launch(launch, tmp)

    def test_copyable_snippets(self):
        with tempfile.TemporaryDirectory() as tmp:
            for target in ("claude-desktop", "cursor", "antigravity", "codex", "deepseek", "vscode", "copilot"):
                with self.subTest(target=target):
                    snippet = subprocess.check_output(
                        [sys.executable, ROOT / "clients/configure.py", target],
                        cwd=tmp, text=True, timeout=10)
                    if target == "codex":
                        launch = tomllib.loads(snippet)["mcp_servers"]["osf-open"]
                    elif target == "deepseek":
                        self.assertTrue(snippet.startswith("- "))
                        entry = json.loads(snippet[2:])
                        self.assertEqual(entry["name"], "@deepseek-ai/dsh-mcp-client")
                        launch = entry["config"]
                        self.assertEqual(launch["transport"], "stdio")
                        self.assertEqual(launch["serverName"], "osf-open")
                    else:
                        launch = json.loads(snippet)["mcpServers"]["osf-open"]
                        if target in ("copilot", "vscode"):
                            self.assertEqual(launch["type"], "local")
                            self.assertEqual(launch["tools"], [t["name"] for t in read("tools.json")])
                    self.assertEqual(launch["args"], [str(ROOT / "server.py")])
                    self.assertEqual(launch["command"], sys.executable)
                    self.check_launch(launch, tmp)
            self.assertEqual(list(Path(tmp).iterdir()), [])
