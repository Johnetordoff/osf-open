"""Run the Publisher suites in CI. They use their own import root, so each gets its own process."""
import subprocess
import sys
import unittest
from pathlib import Path

PUBLISHERS = Path(__file__).resolve().parents[1] / "publishers"


class Publishers(unittest.TestCase):
    def run_suite(self, folder, *names):
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", *names], cwd=folder, capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr[-6000:])

    def test_deposit_and_packets(self):
        self.run_suite(PUBLISHERS, "test_publisher_core", "test_deposit")

    def test_campus_packages(self):
        self.run_suite(PUBLISHERS / "r1", "test_build")


if __name__ == "__main__":
    unittest.main()
