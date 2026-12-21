"""Check conversation language resources and source parity without network access."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = dict(ar="العربية", zh="中文", en="English", fr="Français", ru="Русский", es="Español")


class PluginLanguages(unittest.TestCase):
    def check_languages(self, path):
        content = path.read_text(encoding="utf-8")
        self.assertNotIn("\ufffd", content)
        self.assertEqual(content.count("## Conversation languages"), 1)
        for code, name in LANGUAGES.items():
            lines = [s for s in content.splitlines() if s.startswith(f"| {code} · {name} | ")]
            self.assertEqual(len(lines), 1, (path, code))
            cells = lines[0].strip("|").split("|")
            self.assertEqual(len(cells), 4)
            self.assertTrue(all(cell.strip() for cell in cells))
        for guard in ("RTL Arabic", "zh-Hant", "manual switch", "throttling", "URLs"):
            self.assertIn(guard, content)

    def test_local_catalog(self):
        manifest = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["plugins"])
        for plugin in manifest["plugins"]:
            with self.subTest(plugin=plugin["name"]):
                paths = list((ROOT / plugin["source"]["path"] / "skills").glob("*/SKILL.md"))
                self.assertTrue(paths)
                for path in paths:
                    self.check_languages(path)

    def test_translation_template(self):
        self.check_languages(ROOT / "docs/finders/shared-skills/open-scholarship-scientific-translation/SKILL.md")

    def test_source_parity(self):
        skill = "skills/review-study/SKILL.md"
        merged = (ROOT / skill).read_bytes() + (ROOT / "claude/lookup.md").read_bytes()
        for name in ("osf-open", "osf-open-chat"):
            self.assertEqual((ROOT / "plugins" / name / skill).read_bytes(), merged)
        review = (ROOT / "study-ledger/review/clients/SKILL.md").read_bytes()
        for name in ("study-ledger-review-codex", "study-ledger-review-claude-code"):
            self.assertEqual((ROOT / "plugins" / name / skill).read_bytes(), review)


if __name__ == "__main__":
    unittest.main()
