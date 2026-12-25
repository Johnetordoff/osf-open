import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("master_index", ROOT / "scripts/build_master_plugin_index.py")
INDEX = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INDEX)


class MasterPluginIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = INDEX.build()

    def test_exact_marketplace_coverage_and_stable_unique_ids(self):
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([e["name"] for e in self.value["entries"]], [e["name"] for e in market["plugins"]])
        ids = [e["id"] for e in self.value["entries"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(i.startswith("osf-open/") for i in ids))

    def test_statuses_do_not_conflate_configuration_with_native_or_live(self):
        by_name = {e["name"]: e for e in self.value["entries"]}
        zenodo = by_name["finder-for-zenodo"]
        self.assertEqual(zenodo["clients"]["geminiCLI"]["nativeDiscovery"], "pass")
        self.assertEqual(zenodo["clients"]["geminiCLI"]["liveUseCase"], "unverified")
        self.assertEqual(zenodo["clients"]["antigravity"]["liveUseCase"], "installed-runtime-search-and-exact-lookup-pass")
        dryad = by_name["finder-for-dryad"]
        self.assertEqual(dryad["clients"]["antigravity"]["liveUseCase"], "blocked")
        self.assertIn("no retry", dryad["clients"]["antigravity"]["blocker"])
        self.assertEqual(self.value["summary"]["localModelToolCallingPass"], 0)

    def test_public_index_has_no_absolute_paths_or_secret_values(self):
        text = json.dumps(self.value)
        self.assertNotIn(str(ROOT), text)
        for forbidden in ("api_key", "password", "authorization", "bearer "):
            self.assertNotIn(forbidden, text.lower())

    def test_generated_files_are_current(self):
        for path, value in {
            ROOT / "plugin-index/index.json": json.dumps(self.value, indent=2, ensure_ascii=False) + "\n",
            ROOT / "plugin-index/README.md": INDEX.markdown(self.value),
        }.items():
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_text(encoding="utf-8"), value)


if __name__ == "__main__":
    unittest.main()
