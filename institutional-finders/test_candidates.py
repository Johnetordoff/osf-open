import json, subprocess, tempfile, unittest
from pathlib import Path
from build import ROOT, PROFILES, build

def rpc(i,method,**params):
    return json.dumps(dict(jsonrpc="2.0",id=i,method=method,params=params))+"\n"

class Candidates(unittest.TestCase):
    def test_each_generated_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build(tmp),len(PROFILES))
            self.assertIn('northwestern-prism', PROFILES)
            for key,p in PROFILES.items():
                with self.subTest(key=key):
                    root=Path(tmp)/p["slug"]
                    manifest=json.loads((root/"plugin.json").read_text())
                    self.assertEqual(manifest["name"],p["slug"])
                    self.assertLessEqual(len(manifest["extensions"]["com.openai"]["interface"]["shortDescription"]),30)
                    config=json.loads((root/"mcp.json").read_text())
                    self.assertEqual(config["mcpServers"][p["slug"]]["command"],"node")
                    search=p["key"]+"_search"
                    fetch=p["key"]+"_record"
                    record=("abcde-fghij" if p["kind"]=="invenio" else ("10.60600/YU/TEST01" if key=="yale-dataverse" else "10.25346/S6/TEST01"))
                    mismatch=("aaaaa-bbbbb" if p["kind"]=="invenio" else p["prefix"]+"/XX/OTHER1")
                    draft=("draft-test1" if p["kind"]=="invenio" else p["prefix"]+"/XX/DRAFT1")
                    args=rpc(1,"initialize",protocolVersion="2025-06-18")+rpc(2,"tools/list")
                    for i,name,a in [(3,search,{"query":"climate","limit":1}),(4,fetch,{"id":record}),(5,fetch,{"id":"https://evil.example/private"}),(6,search,{"query":"api_key: secret"}),(7,"delete",{}),(8,fetch,{"id":mismatch}),(9,fetch,{"id":draft})]:
                        args+=rpc(i,"tools/call",name=name,arguments=a)
                    out=subprocess.run(["node","--import",str(ROOT/"fixture.mjs"),"scripts/server.mjs"],cwd=root,input=args,text=True,capture_output=True,check=True,timeout=15)
                    rows={r["id"]:r for r in map(json.loads,out.stdout.splitlines())}
                    self.assertEqual(rows[1]["result"]["serverInfo"]["version"],"0.1.0")
                    self.assertEqual({t["name"] for t in rows[2]["result"]["tools"]},{search,fetch})
                    self.assertTrue(all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in rows[2]["result"]["tools"]))
                    self.assertEqual(rows[3]["result"]["structuredContent"]["records"][0]["title"],"Synthetic institutional citation")
                    actual=rows[4]["result"]["structuredContent"]["record"]
                    self.assertEqual(actual["id"],record)
                    self.assertTrue(actual["doi"].lower().startswith(p["prefix"]+"/"))
                    self.assertNotIn("do-not-return-filename",str(actual))
                    self.assertNotIn("never-return",str(actual))
                    for n in [5,6,8,9]:self.assertTrue(rows[n]["result"]["isError"],rows[n])
                    self.assertEqual(rows[7]["error"]["code"],-32602)

if __name__=="__main__":unittest.main()
