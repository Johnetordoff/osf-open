"""Check delivered Finder guides and campaign pages without provider calls."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOOTERS = json.loads((ROOT / "docs/finders/footer.json").read_text(encoding="utf-8"))
NOTICE = "We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative."
LABEL = "About the Open Scholarship Framework"
URL = "https://openscholarshipframework.org/about/"


class FinderFooters(unittest.TestCase):
    def check_guide(self, path, locales=("en",)):
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(NOTICE), 1, path)
        expected = "\n\n".join(FOOTERS[code] for code in locales)
        self.assertTrue(text.rstrip().endswith("\n\n---\n\n" + expected), path)

    def test_campaign_and_locales(self):
        self.assertEqual(FOOTERS["en"], f"{NOTICE} [{LABEL}]({URL})")
        for code, text in FOOTERS.items():
            self.assertIn("Center for Open Science", text, code)
            locale = code + "/" if code in {"fr", "es"} else ""
            self.assertTrue(text.endswith(f"](https://openscholarshipframework.org/{locale}about/)"), code)
        page = (ROOT / "marketing/index.html").read_text(encoding="utf-8")
        footer, = re.findall(r"<footer>(.*?)</footer>", page, re.S)
        self.assertEqual(footer.count(NOTICE), 1)
        self.assertIn(f'<a href="{URL}">{LABEL}</a>', footer)

    def test_public_guides_and_policies(self):
        for path in ("README.md", "docs/plugins/README.md", "docs/plugins/osf-open.md",
                     "docs/finders/PRIVACY.md", "docs/finders/TERMS.md", "university/README.md",
                     "institutional-finders/README.md", "european-finders/README.md",
                     "addons/science-finders/README.md"):
            self.check_guide(ROOT / path)
        for package in (ROOT / "plugins").glob("finder-for-*"):
            if (package / "plugin.json").exists():
                self.check_guide(package / "README.md")
            for name in ("PRIVACY.md", "TERMS.md"):
                if (package / name).exists():
                    self.check_guide(package / name)

    def test_generated_guides(self):
        with tempfile.TemporaryDirectory() as work:
            for source in ("university", "institutional-finders", "european-finders"):
                target = Path(work) / source
                args = ["--output"] if source == "university" else []
                subprocess.run([sys.executable, "-B", str(ROOT / source / "build.py"), *args, str(target)],
                               check=True, stdout=subprocess.DEVNULL, timeout=90)
                packages = list(target.rglob("finder-for-*/plugin.json"))
                self.assertTrue(packages, source)
                for manifest in packages:
                    folder = manifest.parent
                    locales = ["en"]
                    if source == "european-finders":
                        locales = json.loads((folder / "locales.json").read_text(encoding="utf-8"))
                    self.check_guide(folder / "README.md", locales)
