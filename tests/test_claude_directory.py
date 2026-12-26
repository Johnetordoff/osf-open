"""Check the listing details of the plugins prepared for Anthropic's directory. No network."""
import json
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/Johnetordoff/osf-open"
# Add a folder here when its submission is being prepared.
PREPARED = ("plugins/open-scholarship-finders",
            *("plugins/finder-for-" + name for name in ("zenodo", "figshare", "dryad", "mendeley-data", "pangaea")),
            *("plugins/claude-skills/finder-for-" + name for name in (
                "retractions", "reuse-rights", "replications", "study-families", "missing-data-code")))
# The directory refused this one over images that it cannot check, so it has none.
NO_ICON = "plugins/open-scholarship-finders"


class DirectoryListings(TestCase):
    def test_listing_details_are_complete(self):
        for name in PREPARED:
            with self.subTest(name):
                folder = ROOT / name
                meta = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
                readme = (folder / "README.md").read_text(encoding="utf-8")
                self.assertTrue(readme.startswith(f"# {meta['displayName']}"))
                if name == NO_ICON:
                    self.assertNotIn("icon", meta)
                    self.assertFalse((folder / ".claude-plugin/icon.png").exists())
                else:
                    self.assertTrue((folder / meta["icon"]).is_file())
                self.assertEqual(meta["documentationUrl"], f"{REPO}/tree/main/{name}")
                self.assertEqual(meta["supportUrl"], REPO + "/issues")
                for field, page in ("privacyPolicyUrl", "PRIVACY.md"), ("termsOfServiceUrl", "TERMS.md"):
                    self.assertEqual(meta[field], f"{REPO}/blob/main/docs/finders/{page}")
                    self.assertTrue((ROOT / "docs/finders" / page).is_file())
                # The listing shows the README on its own. HTML images are held for a reviewer.
                self.assertNotRegex(readme, r"<img|\]\(\.\./")
