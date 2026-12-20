import unittest
from invenio_read import *
class Tests(unittest.TestCase):
    def test_sandbox(self):
        self.assertEqual(fetch("zenodo-sandbox","123",lambda url: {"id":123,"metadata":{"title":"test","creators":[{"name":"X"}]}})["creators"],["X"])
    def test_uv(self):
        r=fetch("ultraviolet","8kwtw-sfc84",lambda url: {"id":"8kwtw-sfc84","metadata":{"title":"test","creators":[{"person_or_org":{"name":"X"}}]},"pids":{"doi":{"identifier":"10.1/test"}}})
        self.assertEqual(r["doi"],"10.1/test"); self.assertEqual(r["creators"],["X"])
    def test_origin(self):
        def fake(url):
            self.assertTrue(url.startswith("https://ultraviolet.library.nyu.edu/api/records?")); self.assertIn("a+%26+b",url)
            return {"hits":{"hits":[]}}
        self.assertEqual(search("ultraviolet","a & b",transport=fake),[])
    def test_guard(self):
        with self.assertRaises(ValueError): fetch("evil","1")
        for value in ("../records","1?x=2","https://evil.example",""):
            with self.assertRaises(ValueError): fetch("ultraviolet",value)
    def test_mismatch(self):
        with self.assertRaises(AdapterError): fetch("zenodo-sandbox","1",lambda _:{"id":2,"metadata":{}})
    def test_invalid_limit(self):
        with self.assertRaises(ValueError): search("zenodo-sandbox","x",26)
    def test_ultraviolet_search_checks_bounds_and_record_types(self):
        good = {"id": "synthetic-id", "metadata":{"title":"Fixture"}}
        for rows in ([good, good], [dict(good, id=None)], [dict(good, id=True)],
                     [dict(good, metadata={"title":" "})],
                     [dict(good, metadata={"title":"Fixture", "creators":None})]):
            with self.subTest(rows=rows), self.assertRaises(AdapterError):
                search("ultraviolet", "data", 1, lambda _: {"hits":{"hits":rows}})
        item, = search("ultraviolet", "data", 1, lambda _: {"hits":{"hits":[good]}})
        self.assertEqual(item["source"], "https://ultraviolet.library.nyu.edu/records/synthetic-id")

    def test_conflicting_invenio_dois_rejected(self):
        record = {"id":"synthetic-id", "metadata":{"title":"Example", "doi":"10.1234/example"},
                  "pids":{"doi":{"identifier":"10.1234/other"}}}
        with self.assertRaises(AdapterError):
            fetch("ultraviolet","synthetic-id",lambda _:record)
        record["pids"]["doi"]["identifier"] = "10.1234/EXAMPLE"
        row = fetch("ultraviolet","synthetic-id",lambda _:record)
        self.assertEqual(row["doi"], "10.1234/example")

    def test_doi_must_be_a_clean_identifier(self):
        fixture = {"id": "synthetic-id", "metadata": {"title": "Fixture"}}
        for value in ("not a DOI", "https://private.invalid/item?token=x",
                      "10.58153/../other", "10.58153/example?private=x"):
            with self.subTest(value=value), self.assertRaises(AdapterError):
                fetch("ultraviolet", "synthetic-id", lambda _: {**fixture, "doi": value})
        self.assertEqual(fetch("ultraviolet", "synthetic-id",
            lambda _: {**fixture, "doi": "10.58153/synthetic-id"})["doi"], "10.58153/synthetic-id")

if __name__=="__main__": unittest.main()
