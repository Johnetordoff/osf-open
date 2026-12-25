import unittest
from registry import load_registry, candidates


class RegistryTests(unittest.TestCase):
    def test_all_products(self):
        records = load_registry()
        self.assertEqual(len(records), 12)
        self.assertEqual(sum(r["preferred"] for r in records), 6)
        self.assertTrue(all(r["status"] == "planned" for r in records))

    def test_candidates(self):
        self.assertTrue(any(r["product"] == "Zotero" for r in candidates(".RIS")))
        self.assertEqual(candidates("unknown"), [])
