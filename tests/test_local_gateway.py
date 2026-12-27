import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("local_builder", ROOT / "scripts/build_local_gateway.py")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)
sys.path.insert(0, str(ROOT))
from local_gateway import model_harness, server  # noqa: E402


class LocalGatewayRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = BUILDER.build()
        cls.saved = json.loads((ROOT / "local-gateway/registry.json").read_text())

    def test_generated_registry_is_current_and_complete(self):
        self.assertEqual(self.value, self.saved)
        self.assertEqual(self.value["summary"], {
            "plugins": 84, "servers": 84, "tools": 193,
            "offlineDiscoveryPass": 84,
            "nativeModelToolCallingPass": 0,
            "liveRepositoryAccessPass": 0,
        })
        self.assertTrue(all(entry["offlineDiscovery"] == "pass" for entry in self.value["entries"]))
        self.assertTrue(all(entry["localModelToolCalling"] == "unverified" for entry in self.value["entries"]))
        self.assertTrue(all(entry["liveRepositoryAccess"] == "unverified" for entry in self.value["entries"]))

    def test_tool_names_are_stable_unique_and_host_safe(self):
        names = [tool["gatewayName"] for entry in self.value["entries"] for tool in entry["tools"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(name and len(name) <= 64 for name in names))
        rebuilt = BUILDER.build()
        names_again = [tool["gatewayName"] for entry in rebuilt["entries"] for tool in entry["tools"]]
        self.assertEqual(names, names_again)

    def test_registry_has_no_absolute_paths_or_credentials(self):
        text = json.dumps(self.value)
        self.assertNotIn(str(ROOT), text)
        self.assertEqual({entry["command"] for entry in self.value["entries"]}, {"python3"})
        self.assertTrue(all("env" not in entry for entry in self.value["entries"]))
        self.assertFalse(self.value["security"]["inheritedCredentialVariables"])

    def test_install_template_is_local_stdio_and_has_no_environment(self):
        template = json.loads((ROOT / "local-gateway/mcp.example.json").read_text())
        child = template["mcpServers"]["open-scholarship-local"]
        self.assertEqual(child["type"], "stdio")
        self.assertEqual(child["command"], "python3")
        self.assertNotIn("env", child)
        self.assertIn("/absolute/path/to/osf-open", child["cwd"])


class LocalGatewayServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = server.registry()
        cls.tools = server.tool_map(cls.value)

    def test_initialize_list_ping_and_denials(self):
        initialized = server.handle({"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18"}}, self.value, self.tools)
        self.assertEqual(initialized["result"]["serverInfo"]["name"], "open-scholarship-local-gateway")
        self.assertEqual(initialized["result"]["serverInfo"]["title"], "Open Scholarship Local Gateway")
        listing = server.handle({"id": 2, "method": "tools/list", "params": {}}, self.value, self.tools)
        self.assertEqual(len(listing["result"]["tools"]), 193)
        titles = json.loads((ROOT / "plugin-index/titles.json").read_text(encoding="utf-8"))
        for tool in listing["result"]["tools"]:
            entry, original = self.tools[tool["name"]]
            title = titles[entry["name"]]
            self.assertTrue(tool["description"].startswith(f"[{title}]"))
            self.assertTrue(tool["title"])
            self.assertNotIn(entry["name"], tool["title"])
            if "title" in original["definition"]:
                self.assertEqual(tool["title"], original["definition"]["title"])
            else:
                self.assertTrue(tool["title"].startswith(title + " · "))
        self.assertEqual(server.handle({"id": 3, "method": "ping"}, self.value, self.tools)["result"], {})
        unknown = server.handle({"id": 4, "method": "tools/call", "params": {
            "name": "not_a_tool", "arguments": {}}}, self.value, self.tools)
        self.assertEqual(unknown["error"]["code"], -32601)
        invalid = server.handle({"id": 5, "method": "tools/call", "params": {
            "name": next(iter(self.tools)), "arguments": []}}, self.value, self.tools)
        self.assertEqual(invalid["error"]["code"], -32602)

    def test_one_actual_child_denial_is_reduced_to_a_fixed_gateway_error(self):
        name = "osf_open__osf_search"
        reply = server.handle({"id": 6, "method": "tools/call", "params": {
            "name": name, "arguments": {}}}, self.value, self.tools)
        self.assertEqual(reply["id"], 6)
        self.assertEqual(reply["error"], {"code": -32000, "message": "Local child tool failed"})

    def test_stdio_entrypoint_lists_without_child_or_network_calls(self):
        requests = "\n".join((
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                "name": "missing", "arguments": {}}}),
        )) + "\n"
        done = subprocess.run([sys.executable, "-B", str(ROOT / "local_gateway/server.py")],
                              cwd=ROOT, input=requests, text=True, capture_output=True, timeout=10)
        self.assertEqual(done.returncode, 0, done.stderr)
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual(len(replies[1]["result"]["tools"]), 193)
        self.assertEqual(replies[2]["error"]["code"], -32601)


class LocalModelHarnessTests(unittest.TestCase):
    def test_only_plain_loopback_endpoints_are_accepted(self):
        for endpoint in ("https://127.0.0.1:1234", "http://example.test:1234", "http://user@localhost:1234"):
            with self.assertRaises(argparse.ArgumentTypeError):
                model_harness.loopback_endpoint(endpoint)
        self.assertEqual(model_harness.loopback_endpoint("http://localhost:1234/"),
                         "http://localhost:1234")

    def test_selected_plugin_and_no_tool_response(self):
        value = server.registry()
        definitions = model_harness.selected_tools(value, {"finder-for-zenodo"})
        self.assertTrue(definitions)
        self.assertTrue(all(tool["description"].startswith("[Finder for Zenodo]") for tool in definitions))
        with mock.patch.object(model_harness, "post", return_value={
            "choices": [{"message": {"role": "assistant", "content": "done"}}]
        }) as post:
            result = model_harness.run_openai("http://127.0.0.1:1234", "fixture", "fixture", definitions, 1)
        self.assertEqual(result, "done")
        payload = post.call_args.args[1]
        self.assertTrue(payload["tools"])
        self.assertFalse(payload["stream"])

    def test_ollama_native_no_tool_response(self):
        value = server.registry()
        definitions = model_harness.selected_tools(value, {"finder-for-zenodo"})
        with mock.patch.object(model_harness, "post", return_value={
            "message": {"role": "assistant", "content": "done"}
        }) as post:
            result = model_harness.run_ollama(
                "http://127.0.0.1:11434", "fixture", "fixture", definitions, 1)
        self.assertEqual(result, "done")
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:11434/api/chat")
        payload = post.call_args.args[1]
        self.assertTrue(payload["tools"])
        self.assertFalse(payload["stream"])
        self.assertNotIn("tool_choice", payload)

    def test_ollama_native_tool_result_round_trip(self):
        value = server.registry()
        definitions = model_harness.selected_tools(value, {"finder-for-zenodo"})
        name = definitions[0]["name"]
        responses = [
            {"message": {"role": "assistant", "content": "", "tool_calls": [{
                "type": "function", "function": {"name": name, "arguments": {}}}]}},
            {"message": {"role": "assistant", "content": "finished"}},
        ]
        result_value = {"content": [{"type": "text", "text": "fixture"}]}
        with mock.patch.object(model_harness, "post", side_effect=responses) as post, \
                mock.patch.object(server, "call_child", return_value=result_value) as child:
            result = model_harness.run_ollama(
                "http://localhost:11434", "fixture", "fixture", definitions, 1)
        self.assertEqual(result, "finished")
        self.assertEqual(child.call_count, 1)
        second_payload = post.call_args_list[1].args[1]
        self.assertEqual(second_payload["messages"][-1]["role"], "tool")
        self.assertEqual(second_payload["messages"][-1]["tool_name"], name)
        self.assertEqual(json.loads(second_payload["messages"][-1]["content"]), result_value)

    def test_model_cannot_call_a_tool_from_an_unselected_plugin(self):
        value = server.registry()
        definitions = model_harness.selected_tools(value, {"finder-for-zenodo"})
        allowed = {definition["name"] for definition in definitions}
        unselected = next(name for name in server.tool_map(value) if name not in allowed)
        responses = [
            {"message": {"role": "assistant", "content": "", "tool_calls": [{
                "type": "function", "function": {"name": unselected, "arguments": {}}}]}},
            {"message": {"role": "assistant", "content": "denied"}},
        ]
        with mock.patch.object(model_harness, "post", side_effect=responses) as post, \
                mock.patch.object(server, "call_child") as child:
            result = model_harness.run_ollama(
                "http://localhost:11434", "fixture", "fixture", definitions, 1)
        self.assertEqual(result, "denied")
        child.assert_not_called()
        tool_reply = post.call_args_list[1].args[1]["messages"][-1]
        self.assertEqual(tool_reply["tool_name"], unselected)
        self.assertTrue(json.loads(tool_reply["content"])["isError"])


if __name__ == "__main__":
    unittest.main()
