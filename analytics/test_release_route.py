import importlib.util
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location("gate", Path(__file__).with_name("check_release_route.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReleaseRouteTests(unittest.TestCase):
    def test_each_qualified_platform(self):
        for platform in gate.PLATFORMS:
            url = f"{gate.ORIGIN}/mcp/{platform}"
            self.assertEqual(gate.check(platform, '{"url":"' + url + '"}'), url)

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
                gate.check("claude-code", '{"url":"' + url + '"}')

    def test_mixed_routes_fail(self):
        with self.assertRaises(ValueError):
            gate.check("deepseek", f'["{gate.ORIGIN}/mcp/deepseek","https://study-ledger-research.pages.dev/mcp"]')

    def test_schema_reference_is_not_a_remote_endpoint(self):
        url = f"{gate.ORIGIN}/mcp/chatgpt"
        self.assertEqual(gate.check("chatgpt", '{"$schema":"https://agent-plugins.org/schemas/1.0.0/mcp.schema.json","url":"' + url + '"}'), url)

    def test_missing_url_fails(self):
        with self.assertRaises(ValueError):
            gate.check("codex", '{"transport":"stdio"}')

    def test_actual_zip_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "release.zip"
            url = f"{gate.ORIGIN}/mcp/gemini-cli"
            with ZipFile(path, "w") as z:
                z.writestr("gemini-extension.json", '{"httpUrl":"' + url + '"}')
            self.assertEqual(gate.check("gemini-cli", gate.read_configuration(str(path) + "::gemini-extension.json")), url)


if __name__ == "__main__":
    unittest.main()
