import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("stage",ROOT/"scripts/stage_google_finders.py")
stage=importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)

class GoogleFinderStageTests(unittest.TestCase):
    def fixture(self, tmp, command="node", extra=None):
        root=Path(tmp)/"source"
        root.mkdir()
        (root/"scripts").mkdir()
        (root/"scripts/server.mjs").write_text("// fixture")
        (root/"README.md").write_text("Fixture")
        name="finder-for-example"
        stage.dump(root/"plugin.json",{"name":name,"version":"1.0.0","description":"Public metadata","extensions":{"com.openai":{"interface":{"displayName":"Finder Example"}}}})
        server={"type":"stdio","command":command,"args":["${PLUGIN_ROOT}/scripts/server.mjs"],"cwd":"${PLUGIN_ROOT}"}
        server.update(extra or {})
        stage.dump(root/"mcp.json",{"mcpServers":{name:server}})
        return root,name

    def test_conversion(self):
        with tempfile.TemporaryDirectory() as t:
            root,name=self.fixture(t)
            dest=stage.stage(root,Path(t)/"out")
            g=stage.load(dest/"gemini-extension.json")["mcpServers"][name]
            self.assertEqual(g["args"],["${extensionPath}/scripts/server.mjs"])
            self.assertEqual(g["cwd"],"${extensionPath}")
            a=stage.load(dest/"mcp_config.json")["mcpServers"]["r"]
            self.assertEqual(a["args"],["${PLUGIN_ROOT}/scripts/server.mjs"])
            self.assertTrue((dest/"STAGING.md").is_file())
            self.assertEqual(stage.load(dest/"plugin.json")["extensions"]["com.openai"]["interface"]["displayName"],"Finder Example")
            self.assertFalse((dest/"server.json").exists())

    def test_staging_requires_display_title_separate_from_id(self):
        with tempfile.TemporaryDirectory() as t:
            root, name = self.fixture(t)
            meta = stage.load(root / "plugin.json")
            ui = meta["extensions"]["com.openai"]["interface"]
            for invalid in (None, "", "  ", name, "Finder-For-Example", "finder for example"):
                with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "product title"):
                    ui["displayName"] = invalid
                    stage.dump(root / "plugin.json", meta)
                    stage.make_configs(root)
            del ui["displayName"]
            stage.dump(root / "plugin.json", meta)
            with self.assertRaisesRegex(ValueError, "product title"):
                stage.make_configs(root)
            meta["displayName"] = "Finder for arXiv"
            stage.dump(root / "plugin.json", meta)
            _, _, portable, _ = stage.make_configs(root)
            self.assertEqual(portable["name"], name)
            self.assertEqual(portable["displayName"], "Finder for arXiv")

    def test_reject_credentials_and_unqualified_transport(self):
        for extra in ({"env":{"TOKEN":"fixture"}},{"url":"https://example.org/mcp"},
                      {"type":"http"},{"args":["${PLUGIN_ROOT}/../secret"]}):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as t:
                root,_=self.fixture(t,extra=extra)
                with self.assertRaises(ValueError): stage.make_configs(root)

    def test_university_compact_mode_is_google_only(self):
        with tempfile.TemporaryDirectory() as t:
            root,name=self.fixture(t)
            (root/"data").mkdir()
            (root/"data/sources.json.gz").write_bytes(b"fixture")
            (root/"runtime.py").write_text("# --antigravity-tool-aliases")
            dest=stage.stage(root,Path(t)/"out")
            g=stage.load(dest/"gemini-extension.json")["mcpServers"][name]
            a=stage.load(dest/"mcp_config.json")["mcpServers"]["r"]
            self.assertNotIn("--antigravity-tool-aliases",g["args"])
            self.assertIn("--antigravity-tool-aliases",a["args"])
            self.assertIn("repo_search",(dest/"README.md").read_text())

    def test_python_runtime(self):
        with tempfile.TemporaryDirectory() as t:
            root,name=self.fixture(t,command="python3",extra={"args":["${PLUGIN_ROOT}/runtime.py","example"]})
            (root/"runtime.py").write_text("# fixture")
            _,g,_,_=stage.make_configs(root)
            self.assertEqual(g["mcpServers"][name]["args"],["${extensionPath}/runtime.py","example"])

if __name__=="__main__": unittest.main()

