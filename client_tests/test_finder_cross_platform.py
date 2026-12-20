"""Offline Claude source launch / DeepSeek function schema preflight.

Executes the actual local MCP commands from the Claude manifests. No model
API, provider lookup, remote route, directory submission or adoption claim.
"""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("osf-open", "finder-for-zenodo", "finder-for-harvard-dataverse",
         "finder-for-figshare", "finder-for-dryad", "finder-for-pangaea",
         "finder-for-mendeley-data", "finder-for-university-repositories")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def function_tools(tools):
    """Map read-only MCP definitions to DeepSeek Chat Completions tools."""
    result = []
    for spec in tools:
        annotations = spec.get("annotations", {})
        if annotations.get("readOnlyHint") is not True or annotations.get("destructiveHint") is not False:
            raise ValueError("Not a verified read-only local tool")
        result.append({"type": "function", "function": {
            "name": spec["name"], "description": spec["description"],
            "parameters": spec["inputSchema"],
        }})
    return result


def rpc(id_, method, params=None):
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}}


def launch(name, requests):
    root = ROOT / "plugins" / name
    config = read_json(root / ".mcp.json")["mcpServers"][name]
    command = config["command"]
    if command not in ("python3", "node") or len(config["args"]) != 1:
        raise ValueError("Unsupported manifest command")
    arg = config["args"][0]
    prefix = "${CLAUDE_PLUGIN_ROOT}/"
    if not arg.startswith(prefix):
        raise ValueError("Unexpected launch path")
    path = (root / arg[len(prefix):]).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("Invalid launch path")
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    process = subprocess.run([command, str(path)], input="".join(json.dumps(r)+"\n" for r in requests),
                             cwd=root, env=env, text=True, capture_output=True,
                             timeout=15, check=True)
    responses = [json.loads(line) for line in process.stdout.splitlines()]
    if [r.get("id") for r in responses] != [r["id"] for r in requests]:
        raise ValueError("Unexpected MCP response IDs")
    return responses


class CrossPlatformPreflight(unittest.TestCase):
    def test_source_manifest_and_function_mapping(self):
        marketplace = read_json(ROOT / ".claude-plugin/marketplace.json")["plugins"]
        for name in NAMES:
            with self.subTest(name=name):
                entries = [entry for entry in marketplace if entry["name"] == name]
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0]["source"], "./plugins/" + name)
                manifest = read_json(ROOT / "plugins" / name / ".claude-plugin/plugin.json")
                self.assertEqual(entries[0]["version"], manifest["version"])
                initialize, inventory = launch(name, [rpc(1, "initialize", {"protocolVersion": "2025-11-25"}),
                                                     rpc(2, "tools/list")])
                directory = name == "finder-for-university-repositories"
                expected = name if directory or name in ("osf-open", "finder-for-zenodo") else name.removeprefix("finder-for-") + "-finder"
                self.assertEqual(initialize["result"]["serverInfo"]["name"], expected)
                self.assertEqual(initialize["result"]["serverInfo"]["version"], manifest["version"])
                tools = inventory["result"]["tools"]
                functions = function_tools(tools)
                if name == "osf-open":
                    expected_tools = {"osf_search", "osf_fetch", "osf_files", "osf_contributors"}
                elif directory:
                    expected_tools = {"find_repositories", "university_search", "university_record"}
                elif name == "finder-for-zenodo":
                    expected_tools = {"search_zenodo", "inspect_zenodo_record", "cite_zenodo_record",
                                      "compare_zenodo_records", "research_brief_zenodo", "edit_draft_zenodo"}
                else:
                    key = name.removeprefix("finder-for-").replace("-", "_")
                    expected_tools = {f"{key}_{suffix}" for suffix in
                                      ("search", "record", "cite", "compare", "edit_draft")}
                self.assertSetEqual({t["function"]["name"] for t in functions}, expected_tools)
                self.assertEqual(len({t["function"]["name"] for t in functions}), len(functions))
                self.assertTrue(all(t["function"]["parameters"]["type"] == "object" for t in functions))
                # Empty arguments are invalid for this required-argument catalog;
                # no positive provider reads or model calls in this offline test.
                requests = [rpc(1, "tools/call", {"name": "delete_private_record", "arguments": {}})]
                for i, tool in enumerate(functions, 2):
                    self.assertTrue(tool["function"]["parameters"]["required"])
                    requests.append(rpc(i, "tools/call", {"name": tool["function"]["name"], "arguments": {}}))
                responses = launch(name, requests)
                for response in responses:
                    self.assertTrue("error" in response or response.get("result", {}).get("isError") is True)
                print(name, manifest["version"], len(functions), "read-only functions; invalid calls rejected")


if __name__ == "__main__":
    unittest.main()
