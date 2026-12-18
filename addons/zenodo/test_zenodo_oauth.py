import unittest
from urllib.parse import urlsplit,parse_qs
from zenodo_oauth import *
class Tests(unittest.TestCase):
    def test_authorize(self):
        url=urlsplit(authorization_url("test","state"))
        self.assertEqual(url.netloc,"sandbox.zenodo.org")
        self.assertEqual(parse_qs(url.query)["redirect_uri"],[CALLBACK])
        self.assertEqual(parse_qs(url.query)["scope"],[SCOPE])
    def test_callback(self): self.assertEqual(parse_callback("/callback?code=x&state=abc","abc"),"x")
    def test_state(self):
        for p in ["/callback?code=x&state=bad","/callback?code=x","/callback?code=x&state=abc&state=abc","/other?code=x&state=abc","/callback?error=denied&state=abc"]:
            with self.assertRaises(AdapterError): parse_callback(p,"abc")
    def test_token(self): self.assertEqual(access_token({"token_type":"bearer","scope":SCOPE,"access_token":"fixture"}),"fixture")
    def test_missing_scope(self):
        with self.assertRaises(AdapterError): access_token({"token_type":"Bearer","access_token":"fixture","scope":"deposit:write"})
    def test_bad_type(self):
        with self.assertRaises(AdapterError): access_token({"access_token":"fixture","token_type":"other"})
if __name__=="__main__": unittest.main()
