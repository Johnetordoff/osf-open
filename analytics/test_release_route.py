import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location("gate", Path(__file__).with_name("check_release_route.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def configuration(platform, url):
    if platform == "antigravity":
        return {"mcpServers": {"study-ledger": {"serverUrl": url}}}
    if platform == "gemini-cli":
        return {"mcpServers": {"study-ledger": {"httpUrl": url}}}
    if platform == "registry":
        return {"remotes": [{"type": "streamable-http", "url": url}]}
    if platform == "deepseek":
        return [{"insert": [{"config": {"serverName": "study-ledger",
                                        "transport": "streamable-http", "url": url}}]}]
    if platform in ("chatgpt", "codex", "claude", "claude-code"):
        name = "osf-open" if platform == "codex" else "study-ledger"
        transport = "http" if platform.startswith("claude") else "streamable-http"
        return {"mcpServers": {name: {"type": transport, "url": url}}}
    return {"url": url}


class ReleaseRouteTests(unittest.TestCase):
    def test_each_qualified_platform(self):
        for platform in gate.PLATFORMS:
            url = f"{gate.ORIGIN}/mcp/{platform}"
            data = configuration(platform, url)
            self.assertEqual(gate.check(platform, json.dumps(data)), url)

    def test_packaged_clients_reject_description_only_and_missing_servers(self):
        for platform in ("codex", "chatgpt", "claude", "claude-code", "gemini-cli", "antigravity", "registry", "deepseek"):
            url = f"{gate.ORIGIN}/mcp/{platform}"
            for data in ({"description": url, "mcpServers": {}, "remotes": []},
                         [{"description": url, "insert": []}], {"url": url}, None):
                with self.subTest(platform=platform, data=data), self.assertRaises(ValueError):
                    gate.check(platform, json.dumps(data))

    def test_url_only_platforms_require_an_explicit_unambiguous_setting(self):
        for platform in set(gate.PLATFORMS) - gate.ROUTES.keys():
            url = f"{gate.ORIGIN}/mcp/{platform}"
            for data in ({"description": url}, {"url": url, "command": "python3"},
                         {"url": "https://example.org", "notes": url}, [url], url):
                with self.subTest(platform=platform, data=data), self.assertRaises(ValueError):
                    gate.check(platform, json.dumps(data))
            with self.assertRaises(ValueError):
                gate.check(platform, url)

    def test_duplicate_json_settings_are_rejected(self):
        url = f"{gate.ORIGIN}/mcp/chatgpt"
        text = json.dumps(configuration("chatgpt", url))
        duplicate = text.replace('"url":', '"url": "https://example.org", "url":')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            gate.check("chatgpt", duplicate)

    def test_mixed_routes_are_checked_after_decoding_json(self):
        data = configuration("chatgpt", f"{gate.ORIGIN}/mcp/chatgpt")
        data["description"] = "https://example.org/mcp/other"
        text = json.dumps(data).replace("example.org/", "example.org" + chr(92) + "/")
        with self.assertRaises(ValueError):
            gate.check("chatgpt", text)

    def test_claude_code_requires_a_single_http_transport(self):
        url = f"{gate.ORIGIN}/mcp/claude-code"
        for change in ({"type": "stdio"}, {"command": "python3"}, {"httpUrl": url}):
            data = configuration("claude-code", url)
            data["mcpServers"]["study-ledger"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                gate.check("claude-code", json.dumps(data))

    def test_gemini_requires_the_configured_study_ledger_server(self):
        url = f"{gate.ORIGIN}/mcp/gemini-cli"
        for servers in (None, {}, [], {"other": {"httpUrl": url}},
                        {"study-ledger": None}, {"study-ledger": {"url": url}},
                        {"study-ledger": {"httpUrl": "https://example.org/other"}},
                        {"study-ledger": {"httpUrl": url, "command": "python3"}}):
            data = {"description": url, "mcpServers": servers}
            with self.subTest(servers=servers), self.assertRaises(ValueError):
                gate.check("gemini-cli", json.dumps(data))
        for raw in (json.dumps({"description": url}), json.dumps([url]), '{"url":"' + url + '"'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                gate.check("gemini-cli", raw)

    def test_legacy_shared_aggregate_and_wrong_platform_fail(self):
        for url in (
            "https://study-ledger-research.pages.dev/mcp",
            "https://study-ledger-research.pages.dev/mcp/claude-code",
            f"{gate.ORIGIN}/mcp/unattributed",
            f"{gate.ORIGIN}/mcp/chatgpt",
            f"{gate.ORIGIN}/mcp/claude-code?x=1",
            f"http://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-code",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                gate.check("claude-code", json.dumps(configuration("claude-code", url)))

    def test_mixed_routes_fail(self):
        data = configuration("deepseek", f"{gate.ORIGIN}/mcp/deepseek")
        data[0]["description"] = "https://study-ledger-research.pages.dev/mcp"
        with self.assertRaises(ValueError):
            gate.check("deepseek", json.dumps(data))

    def test_schema_reference_is_not_a_remote_endpoint(self):
        url = f"{gate.ORIGIN}/mcp/chatgpt"
        data = configuration("chatgpt", url)
        data["$schema"] = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
        self.assertEqual(gate.check("chatgpt", json.dumps(data)), url)

    def test_missing_url_fails(self):
        with self.assertRaises(ValueError):
            gate.check("codex", '{"transport":"stdio"}')

    def test_mixed_route_diagnostic_never_echoes_unexpected_urls(self):
        data = configuration("codex", f"{gate.ORIGIN}/mcp/codex")
        data["description"] = "https://example.org/mcp/other?diagnostic=sample-value"
        with self.assertRaises(ValueError) as result:
            gate.check("codex", json.dumps(data))
        self.assertIn("codex", str(result.exception))
        self.assertNotIn("example.org", str(result.exception))
        self.assertNotIn("sample-value", str(result.exception))

    def test_corrupt_zip_has_a_clean_cli_failure(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "incomplete.zip"
            archive.write_bytes(b"truncated")
            result = subprocess.run(
                [sys.executable, "-B", gate.__file__, "--platform", "chatgpt",
                 f"{archive}::mcp.json"], text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_actual_zip_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "release.zip"
            url = f"{gate.ORIGIN}/mcp/gemini-cli"
            with ZipFile(path, "w") as z:
                z.writestr("gemini-extension.json",
                           json.dumps({"mcpServers": {"study-ledger": {"httpUrl": url}}}))
            self.assertEqual(gate.check("gemini-cli", gate.read_configuration(str(path) + "::gemini-extension.json")), url)



class FinderRouteTests(unittest.TestCase):
    route = gate.ORIGIN + "/finder/finder-for-arxiv/mcp/claude-code"

    def config(self, server):
        return json.dumps({"mcpServers": {"finder-for-arxiv": server}})

    def test_own_route_passes(self):
        self.assertEqual(gate.check_finder("claude-code", "finder-for-arxiv",
                                           self.config({"type": "http", "url": self.route})), self.route)

    def test_direct_site_other_plugin_platform_or_extra_fields_fail(self):
        for server in ({"type": "http", "url": "https://arxiv-finder.johnetordoff.chatgpt.site/api/mcp"},
                       {"type": "http", "url": gate.ORIGIN + "/finder/finder-for-biorxiv/mcp/claude-code"},
                       {"type": "http", "url": gate.ORIGIN + "/finder/finder-for-arxiv/mcp/claude"},
                       {"type": "http", "url": self.route, "headers": {"x-analytics-installation": "a" * 32}},
                       {"command": "node", "url": self.route}):
            with self.subTest(server=server), self.assertRaises(ValueError):
                gate.check_finder("claude-code", "finder-for-arxiv", self.config(server))

    def test_two_servers_or_bad_name_fail(self):
        two = json.dumps({"mcpServers": {"a": {"type": "http", "url": self.route}, "b": {"type": "http", "url": self.route}}})
        with self.assertRaises(ValueError):
            gate.check_finder("claude-code", "finder-for-arxiv", two)
        with self.assertRaises(ValueError):
            gate.check_finder("claude-code", "../x", self.config({"type": "http", "url": self.route}))

if __name__ == "__main__":
    unittest.main()
