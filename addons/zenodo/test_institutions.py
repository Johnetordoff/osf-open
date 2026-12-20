import unittest
from institutions import *
class Tests(unittest.TestCase):
    def test_uva(self):
        f=lambda u: b'{"status":"OK","data":{"items":[{"global_id":"doi:10.18130/V3/TEST","name":"fixture"}]}}'
        self.assertEqual(uva_search("test",1,f)[0]["id"],"doi:10.18130/V3/TEST")
    def test_limit(self):
        with self.assertRaises(ValueError): uva_search("x",26)
    def test_oai(self):
        f=lambda u:b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><Identify><repositoryName>VCU fixture</repositoryName></Identify></OAI-PMH>'
        self.assertEqual(vcu_identify(f)["name"],"VCU fixture")
    def test_invalid_oai(self):
        with self.assertRaises(AdapterError): vcu_identify(lambda u:b"<html/>")
    def test_uva_rejects_untrusted_or_mismatched_ranked_links(self):
        row = dict(global_id="doi:10.18130/V3/EXAMPLE", name="Fixture",
                   url="https://doi.org/10.18130/V3/EXAMPLE")
        def payload(items):
            return json.dumps({"status":"OK", "data":{"items":items}}).encode()
        for bad in ([dict(row, url="https://doi.org/10.18130/V3/OTHER")],
                    [dict(row, url="https://example.invalid/record")],
                    [dict(row, name=" ")], [row, row], [None]):
            with self.subTest(bad=bad), self.assertRaises(AdapterError):
                uva_search("rivers", 1, lambda _: payload(bad))
        found, = uva_search("rivers", 1, lambda _: payload([row]))
        self.assertEqual((found["id"], found["source"]), (row["global_id"], row["url"]))

    def test_uva_preserves_clean_native_landing_identity(self):
        def result(pid, url):
            row = dict(global_id=pid, name="Fixture", url=url)
            return uva_search("rivers", 1, lambda _: json.dumps({"status":"OK", "data":{"items":[row]}}))
        landing = "https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FEXAMPLE"
        pid = "doi:10.18130/V3/EXAMPLE"
        with self.assertRaises(AdapterError):
            result(pid, landing + "&other=value")
        with self.assertRaises(AdapterError):
            result("doi:10.18130/../EXAMPLE", "https://doi.org/10.18130/../EXAMPLE")
        row, = result(pid, landing)
        self.assertEqual(row["source"], "https://doi.org/10.18130/V3/EXAMPLE")

    def test_uva_bad_ranking_response_is_an_adapter_error(self):
        for raw in (b"not JSON", b"null", b'{"status":"OK","data":{}}'):
            with self.subTest(raw=raw), self.assertRaises(AdapterError):
                uva_search("rivers", 1, lambda _: raw)
        self.assertEqual(uva_search("rivers", 1, lambda _: b'{"status":"OK","data":{"items":[]}}'), [])

    def test_vcu_rejects_wrong_identity_or_broken_xml(self):
        def identify(name):
            return ('<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><Identify>'
                    '<repositoryName>' + name + '</repositoryName></Identify></OAI-PMH>').encode()
        for bad in (identify("   "), identify("Other College"), b"<bad"):
            with self.subTest(bad=bad), self.assertRaises(AdapterError):
                vcu_identify(lambda _: bad)
        def answer(url):
            self.assertEqual(url, VCU + "?verb=Identify")
            return identify("VCU Scholars Compass")
        self.assertEqual(vcu_identify(answer)["name"], "VCU Scholars Compass")

    def test_uva_ranked_citation_can_be_reused_by_exact_lookup(self):
        row = {"global_id": "doi:10.18130/V3/TEST", "name": "Fixture"}
        for pid in ("doi:10.7910/DVN/OTHER", "doi:10.18130/V3/../OTHER", "doi: 10.18130/V3/TEST"):
            with self.subTest(pid=pid), self.assertRaises(AdapterError):
                uva_search("fixture", 1, lambda _: json.dumps(
                    {"status": "OK", "data": {"items": [{**row, "global_id": pid}]}}))
        results = uva_search("fixture", 1, lambda _: json.dumps(
            {"status": "OK", "data": {"items": [row]}}))
        from test_uva_citation import release
        item, = uva_search(results[0]["id"], 1, lambda _: release())
        self.assertEqual(item["version"], "1.0")
        self.assertEqual(results[0]["id"], row["global_id"])

    def test_vcu_error_and_duplicate_identity_are_not_discovery_success(self):
        head = '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        tail = '</OAI-PMH>'
        ok = '<Identify><repositoryName>VCU Scholars Compass</repositoryName></Identify>'
        for body in (ok + '<error code="badVerb">error</error>', ok + ok,
                     '<Identify><repositoryName>VCU Scholars Compass</repositoryName>'
                     '<repositoryName>Other repository</repositoryName></Identify>'):
            with self.subTest(body=body), self.assertRaises(AdapterError):
                vcu_identify(lambda _: (head + body + tail).encode())
        self.assertEqual(vcu_identify(lambda _: (head + ok + tail).encode())["name"], "VCU Scholars Compass")

if __name__=="__main__": unittest.main()
