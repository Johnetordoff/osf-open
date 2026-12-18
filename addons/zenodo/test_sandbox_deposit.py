import hashlib, unittest
from sandbox_deposit import *

class SandboxTests(unittest.TestCase):
    def test_success(self):
        data=paper(); record={"id":123,"metadata":META, "files": [{"filename":FILENAME,
            "filesize":len(data), "checksum":hashlib.md5(data, usedforsecurity=False).hexdigest()}]}
        draft={"id":123,"metadata":META,"files":[],"links":{"bucket":BASE+"/api/files/abc"}}
        public={**record, "doi":"10.5072/zenodo.123"}
        calls=[]; receipts=[]
        def fake(method,url,token,payload=None,content_type="application/json"):
            calls.append((method,url,token))
            if method=="POST" and url==DEPOSIT: return draft
            if method=="PUT":
                self.assertEqual(payload,data)
                self.assertEqual(content_type,"application/octet-stream")
                return {}
            if url==DEPOSIT+"/123" and method=="GET": return record
            if url.endswith("/actions/publish"): return {}
            self.assertIsNone(token); return public
        result=run("fixture-only", receipts.append, fake, publish=True)
        self.assertEqual(result["url"],BASE+"/records/123")
        self.assertEqual([m for m,_,_ in calls],["POST","PUT","GET","POST","GET"])
        self.assertEqual(receipts[-1]["state"],"public_verified")
    def test_guard(self):
        for url in ["https://zenodo.org/api/records/1", "https://sandbox.zenodo.org.evil/api/records/1",
                    "http://sandbox.zenodo.org/api/records/1","https://sandbox.zenodo.org/api/records/1?token=x"]:
            with self.assertRaises(AdapterError): check_url(url)
    def test_wrong_bucket(self):
        with self.assertRaises(AdapterError): bucket_url({"links":{"bucket":"https://zenodo.org/api/files/abc"}})
    def test_bad_checksum(self):
        with self.assertRaises(AdapterError): verify_record({"id":1,"metadata":META,
          "files":[{"filename":FILENAME,"filesize":len(paper()),"checksum":"wrong"}]}, "1", paper())
    def test_no_publish_default(self):
        data=paper(); record={"id":123,"metadata":META,"files":[{"filename":FILENAME,
            "filesize":len(data),"checksum":hashlib.md5(data,usedforsecurity=False).hexdigest()}]}
        calls=[]
        def fake(method,url,token,payload=None,content_type="application/json"):
            calls.append(method); return record
        self.assertEqual(run("fixture",lambda _:None,fake,resume="123")["state"],"draft_verified")
        self.assertEqual(calls,["GET","GET"])
    def test_no_token(self):
        with self.assertRaises(AdapterError): run("",lambda _:None,lambda *a: self.fail("network"))
    def test_pdf(self):
        self.assertTrue(paper().startswith(b"%PDF-1.4")); self.assertIn(b"%%EOF",paper())

if __name__=="__main__": unittest.main()

