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
if __name__=="__main__": unittest.main()
