import unittest
from institutions import *
class Tests(unittest.TestCase):
    def test_uva(self):
        f=lambda u: b'{"status":"OK","data":{"items":[{"global_id":"doi:10.1/test","name":"fixture"}]}}'
        self.assertEqual(uva_search("test",1,f)[0]["id"],"doi:10.1/test")
    def test_limit(self):
        with self.assertRaises(ValueError): uva_search("x",26)
    def test_oai(self):
        f=lambda u:b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><Identify><repositoryName>VCU fixture</repositoryName></Identify></OAI-PMH>'
        self.assertEqual(vcu_identify(f)["name"],"VCU fixture")
    def test_invalid_oai(self):
        with self.assertRaises(AdapterError): vcu_identify(lambda u:b"<html/>")
if __name__=="__main__": unittest.main()
