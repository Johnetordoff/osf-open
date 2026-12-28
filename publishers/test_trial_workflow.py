"""Offline checks for the three manual test-site bindings. Never fetch a secret."""
from pathlib import Path
import unittest


WORKFLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/publisher-test-site.yml").read_text(encoding="utf-8")


class TrialWorkflow(unittest.TestCase):
    def test_manual_main_only(self):
        triggers = WORKFLOW.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual([line for line in triggers.splitlines() if line.startswith("  ") and not line.startswith("   ")],
                         ["  workflow_dispatch:"])
        self.assertIn("permissions: {}", WORKFLOW)
        self.assertIn("if: github.repository == 'Johnetordoff/osf-open' && github.ref == 'refs/heads/main'", WORKFLOW)

    def test_one_fixed_binding_per_site(self):
        self.assertEqual(WORKFLOW.count("secrets."), 3)
        steps = WORKFLOW.split("\n      - name: ")[1:]
        for site, key in (("dataverse", "DATAVERSE_DEMO_TOKEN"), ("zenodo", "ZENODO_SANDBOX_TOKEN"),
                          ("dryad", "DRYAD_SANDBOX_TOKEN")):
            with self.subTest(site=site):
                step, = (part for part in steps if f"if: inputs.site == '{site}'\n" in part)
                self.assertIn("OSF_PUBLISHER_TOKEN: $" + "{{ secrets." + key + " }}\n", step)
                check = step.index('[[ -n "$' + '{OSF_PUBLISHER_TOKEN//[[:space:]]/}" ]] ||')
                call = step.index("python3 -B publishers/trial.py " + site + " ")
                self.assertIn("exit 1", step[check:call])
                self.assertEqual("--collection=" in step, site == "dataverse")
