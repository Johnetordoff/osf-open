"""Study Ledger's comparison and batch report in the OSF skill of Open Scholarship Finders. No network."""
import importlib
import io
import json
import re
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase, main, skipUnless
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parent.parent / "claude/open-scholarship-finders-scripts"
SKILL = PLUGIN / "skills/review-osf-study"
PLAN = {"id": "abcde", "kind": "registration", "title": "Plan", "url": "https://osf.io/abcde/", "withdrawn": False, "truncated": False,
        "date_registered": "2024-03-01T10:00:00", "registration_responses": {"q1": "Reading accuracy"}}
PAPER = {"id": "fghij_v2", "kind": "preprint", "title": "Report", "url": "https://osf.io/preprints/osf/fghij_v2/", "withdrawn": False,
         "truncated": False, "date_published": "2024-03-19T08:00:00", "description": "We measured reading.",
         "prereg_links": ["https://osf.io/abcde/"]}


class Compare(TestCase):
    def setUp(self):
        self.enterContext(patch.dict(sys.modules))
        self.enterContext(patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]))
        for name in ("osf", "osf_api", "server"):
            sys.modules.pop(name, None)
        self.osf = importlib.import_module("osf")
        self.api = sys.modules["server"].osf_api

    def ask(self, paper=PAPER, **arguments):
        def fetch(kind, identifier):
            self.assertIn(identifier, ("abcde", "fghij_v2"))
            return PLAN if kind == "registration" else paper
        text = json.dumps({"name": "osf_compare", "arguments": arguments or {"registration": "abcde", "preprint": "fghij_v2"}})
        with (patch.object(self.api, "fetch", fetch), redirect_stdout(io.StringIO()) as out,
              patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode())))):
            code = self.osf.run()
        return code, json.loads(out.getvalue())

    def test_a_linked_pair_gives_the_days_between_the_dates(self):
        code, found = self.ask()
        self.assertEqual((code, found["link_status"], found["publication_minus_registration_days"]), (0, "explicit", 18))
        self.assertIn("does not establish", found["scope"])

    def test_no_link_gives_no_dates(self):
        _, found = self.ask(dict(PAPER, prereg_links=["https://osf.io/zzzzz/"]))
        self.assertEqual((found["link_status"], found["publication_minus_registration_days"]), ("unconfirmed", None))

    def test_one_missing_id_is_refused(self):
        code, found = self.ask(registration="abcde")
        self.assertEqual((code, found), (1, {"error": "Invalid public OSF lookup."}))


class Report(TestCase):
    """The commands in SKILL.md, run from the skill's folder."""

    def make(self, *options):
        return subprocess.run(["node", "scripts/review/cli.mjs", *options], cwd=SKILL, capture_output=True, encoding="utf-8", timeout=30)

    @skipUnless(shutil.which("node"), "needs Node.js")
    def test_the_invented_example_makes_both_reports(self):
        self.assertIn("node scripts/review/cli.mjs scripts/cases.json > review.html", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        page = self.make("scripts/cases.json")
        self.assertEqual((page.returncode, page.stderr), (0, ""))
        self.assertIn("Synthetic protocol A", page.stdout)
        first, second = json.loads(self.make("scripts/cases.json", "--json").stdout)["results"]
        self.assertEqual({row["key"]: row["status"] for row in first["comparisons"]},
                         {"primary": "different", "secondary": "different", "sample": "different", "analysis": "different"})
        self.assertEqual({row["key"]: row["status"] for row in second["comparisons"]},
                         {"primary": "match", "secondary": "missing", "sample": "match", "analysis": "missing"})

    @skipUnless(shutil.which("node"), "needs Node.js")
    def test_a_missing_file_is_explained(self):
        done = self.make("no-such-file.json")
        self.assertEqual(done.returncode, 2)
        self.assertIn("1–50 cases", done.stderr)

    def test_it_names_only_known_sites(self):
        allowed = set(re.findall(r"^\| `([^`]+)` \|", (PLUGIN / "README.md").read_text(encoding="utf-8"), re.MULTILINE))
        links = {"osf.io", "doi.org", "figshare.com", "github.com", "study-ledger-research.pages.dev", "openscholarshipframework.org"}
        for path in (SKILL / "scripts").rglob("*.mjs"):
            with self.subTest(path.name):
                named = {h.replace("\\", "") for h in re.findall(r"https:(?:\\?/){2}((?:[a-z0-9-]+\\?\.)+[a-z]+)", path.read_text(encoding="utf-8"))}
                self.assertLessEqual(named, allowed | links)


if __name__ == "__main__":
    main()
