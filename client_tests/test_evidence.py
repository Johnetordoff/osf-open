from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.check_evidence import checkpoint, evaluate


class Evidence(TestCase):
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    commit = "a" * 40
    plan = dict(case_id="S05", profile="uat1", operation="create_file", role="writer",
                expected="verified file", origin="https://api.uat1.osf.io", write=True)
    good = dict(plan, status="passed", mode="live", simulated=False, executed=True,
                observed="verified file", utc=now.isoformat(), commit=commit, evidence="example",
                requests=9, mutation_calls=2, cleanup="verified", readback="verified file")

    def check(self, rows):
        return evaluate([self.plan], rows, self.commit, self.now)

    def test_S10_scope_and_freshness(self):
        self.assertTrue(self.check([self.good])["complete"])
        for error in (dict(profile="production"), dict(mode="local"), dict(executed=False),
                      dict(commit="0"*40), dict(utc="2026-12-01T00:00:00Z"), dict(requests=0),
                      dict(mutation_calls=0), dict(cleanup="unknown"), dict(simulated=True),
                      dict(origin="other"), dict(evidence=""), dict(observed="different")):
            with self.subTest(error=error), self.assertRaises(ValueError):
                self.check([{**self.good, **error}])

    def test_S10_checkpoint_survives_interruption(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "verified.json"
            path.write_text("previous")
            for state in ("failed", "untested", "blocked", "skipped", "partial", "unsupported", None):
                result = self.check([{**self.good, "status": state}] if state else [])
                self.assertFalse(result["complete"])
                checkpoint(path, result)
                self.assertEqual(path.read_text(), "previous")
            with patch("scripts.check_evidence.os.replace", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    checkpoint(path, self.check([self.good]))
            self.assertEqual(path.read_text(), "previous")
            checkpoint(path, self.check([self.good]))
            self.assertIn('"complete": true', path.read_text())
