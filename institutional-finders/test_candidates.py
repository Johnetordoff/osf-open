import json, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from build import ROOT, PROFILES, VERSION, build

def rpc(i,method,**params):
    return json.dumps(dict(jsonrpc="2.0",id=i,method=method,params=params))+"\n"

class Candidates(unittest.TestCase):
    def test_each_generated_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build(tmp),len(PROFILES))
            self.assertIn("northwestern-prism", PROFILES)
            for key,p in PROFILES.items():
                with self.subTest(key=key):
                    root=Path(tmp)/p["slug"]
                    manifest=json.loads((root/"plugin.json").read_text())
                    self.assertEqual(manifest["name"],p["slug"])
                    self.assertLessEqual(len(manifest["extensions"]["com.openai"]["interface"]["shortDescription"]),30)
                    config=json.loads((root/"mcp.json").read_text())
                    self.assertEqual(config["mcpServers"][p["slug"]]["command"],"python3")
                    search=p["key"]+"_search"
                    fetch=p["key"]+"_record"
                    record=("abcde-fghij" if p["kind"]=="invenio" else ("10.60600/YU/TEST01" if key=="yale-dataverse" else "10.25346/S6/TEST01"))
                    mismatch=("aaaaa-bbbbb" if p["kind"]=="invenio" else p["prefix"]+"/XX/OTHER1")
                    draft=("draft-test1" if p["kind"]=="invenio" else p["prefix"]+"/XX/DRAFT1")
                    args=rpc(1,"initialize",protocolVersion="2025-06-18")+rpc(2,"tools/list")
                    for i,name,a in [(3,search,{"query":"climate","limit":1}),(4,fetch,{"id":record}),(5,fetch,{"id":"https://evil.example/private"}),(6,search,{"query":"api_key: secret"}),(7,"delete",{}),(8,fetch,{"id":mismatch}),(9,fetch,{"id":draft})]:
                        args+=rpc(i,"tools/call",name=name,arguments=a)
                    out=subprocess.run([sys.executable,"-I","-B",str(ROOT/"fixture.py"),"runtime.py"],cwd=root,input=args,text=True,capture_output=True,check=True,timeout=15)
                    rows={r["id"]:r for r in map(json.loads,out.stdout.splitlines())}
                    self.assertEqual(rows[1]["result"]["serverInfo"]["version"],VERSION)
                    self.assertEqual({t["name"] for t in rows[2]["result"]["tools"]},{search,fetch})
                    self.assertTrue(all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in rows[2]["result"]["tools"]))
                    self.assertEqual(rows[3]["result"]["structuredContent"]["records"][0]["title"],"Synthetic institutional citation")
                    actual=rows[4]["result"]["structuredContent"]["record"]
                    self.assertEqual(actual["id"],record)
                    self.assertTrue(actual["doi"].lower().startswith(p["prefix"] + "/"))
                    self.assertIsNone(actual["authorCount"])
                    self.assertEqual(out.stderr.strip(), "fixture_requests=4")
                    if p["kind"]=="dataverse":
                        self.assertEqual(actual["restrictedFileCount"],1)
                        self.assertIsNone(actual["terms"])
                    else:
                        self.assertEqual(actual["fileAccess"],"restricted")
                    self.assertNotIn("do-not-return-filename",str(actual))
                    self.assertNotIn("never-return",str(actual))
                    for n in [5,6,8,9]:self.assertTrue(rows[n]["result"]["isError"],rows[n])
                    self.assertEqual(rows[7]["error"]["code"],-32602)


    def test_messages_follow_the_language_and_records_do_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            for key, p in PROFILES.items():
                record = "abcde-fghij" if p["kind"] == "invenio" else p["prefix"] + ("/YU" if key == "yale-dataverse" else "/S6") + "/TEST01"
                calls = [(name, dict(arguments, **({"language": language} if language else {})))
                         for language in (None, "ar", "zh", "fr", "ru", "es", "de")
                         for name, arguments in ((p["key"] + "_record", {"id": record}), (p["key"] + "_search", {"query": "https://x.org"}))]
                lines = "".join(rpc(i, "tools/call", name=name, arguments=arguments) for i, (name, arguments) in enumerate(calls, 1))
                out = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "fixture.py"), "runtime.py"], cwd=Path(tmp) / p["slug"],
                                     input=lines, encoding="utf-8", capture_output=True, check=True, timeout=15)
                rows = [json.loads(line)["result"] for line in out.stdout.splitlines()]
                english, refusal = rows[0]["structuredContent"], rows[1]["content"][0]["text"]
                self.assertTrue(refusal.endswith("use only its id. " + p["idHelp"]))
                self.assertNotIn("language", english)
                for i, language in enumerate(("ar", "zh", "fr", "ru", "es"), 1):
                    with self.subTest(key=key, language=language):
                        direction = "rtl" if language == "ar" else "ltr"
                        self.assertEqual(rows[2 * i]["structuredContent"], dict(english, language=language, direction=direction))
                        text = rows[2 * i + 1]["content"][0]["text"]
                        self.assertNotIn(p["idHelp"], text)
                        self.assertIn(p["example"] if p["kind"] == "invenio" else p["prefix"], text)
                        self.assertNotIn("{", text)
                self.assertEqual([r["content"][0]["text"] for r in rows[12:]], [refusal] * 2)

    def test_catalog_and_queue(self):
        queue = re.findall(r"^\| \d+ \| [^|]+ \| [^|]+ \| ([a-z0-9-]+) \|", (ROOT / "QUEUE.md").read_text(), re.M)
        self.assertGreaterEqual(len(queue), 22)
        self.assertEqual(len(set(queue)), len(queue))
        self.assertEqual(len({p["key"] for p in PROFILES.values()}), len(PROFILES))
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            self.assertEqual({p.name for p in Path(tmp).iterdir()}, {p["slug"] for p in PROFILES.values()})
            for key, p in PROFILES.items():
                with self.subTest(profile=key):
                    self.assertIn(p["slug"], queue)
                    self.assertEqual(p["slug"], "finder-for-" + key)
                    self.assertEqual(p["key"], key.replace("-", "_"))
                    self.assertRegex(p["origin"], r"^https://[a-z0-9.-]+\.edu$")
                    guide = (Path(tmp) / p["slug"] / "README.md").read_text()
                    for op in ("_search", "_record"):
                        self.assertIn(p["key"] + op, guide)

    def exercise(self, p, calls, requests):
        lines = "".join(rpc(i, "tools/call", name=p["key"] + "_" + op, arguments=args)
                        for i, (op, args) in enumerate(calls))
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            run = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "fixture.py"), "runtime.py"],
                                 cwd=Path(tmp)/p["slug"], input=lines, text=True, capture_output=True,
                                 timeout=12, check=True)
        self.assertEqual(run.stderr.strip(), f"fixture_requests={requests}")
        for marker in ["never-return", "do-not-return-filename", "secret.example"]:
            self.assertNotIn(marker, run.stdout)
        rows = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual([r["id"] for r in rows], list(range(len(calls))))
        for r in rows:
            result = r["result"]
            if "structuredContent" in result:
                self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
        return [r["result"] for r in rows]

    def test_search_omissions_and_page_two(self):
        for key, p in PROFILES.items():
            with self.subTest(profile=key):
                calls = [("search", dict(query=q, page=n, limit=4)) for q,n in
                         [("empty fixture",1), ("invalid fixture",1), ("climate",1), ("climate",2)]]
                empty, invalid, first, second = self.exercise(p, calls, 4)
                self.assertEqual(empty["structuredContent"]["records"], [])
                self.assertTrue(invalid["isError"])
                first, second = first["structuredContent"], second["structuredContent"]
                self.assertTrue(first["hasMore"])
                self.assertEqual(second["count"], 1)
                self.assertEqual(second["omittedCount"], 3)
                self.assertTrue(second["warnings"])
                row = second["records"][0]
                self.assertNotEqual(first["records"][0]["id"], row["id"])
                self.assertEqual(row["title"], "Second citation")
                if p["kind"] == "invenio":
                    self.assertIsNone(second["hasMore"])
                    self.assertEqual(row["fileAccess"], "embargoed")
                    self.assertEqual(row["authors"], ["A Researcher"])
                else:
                    self.assertFalse(second["hasMore"])

    def test_private_or_invalid_inputs_never_reach_provider(self):
        for key, p in PROFILES.items():
            with self.subTest(profile=key):
                calls = [("search", {"query":q}) for q in [
                    "  Bearer secret.example", "client_secret=secret.example", "api_key: secret.example",
                    "view_only = secret.example", "authorization: secret.example", "test@secret.example",
                    "https://secret.example", "title\u202e", "x" * 161, "  "]]
                calls += [("search", dict(query="climate", page=0)),
                          ("search", dict(query="climate", limit=11)),
                          ("record", dict(id="https://secret.example/private")),
                          ("record", dict(id="10.9999/OTHER/12345")),
                          ("record", dict(id=p["example"], extra=True))]
                self.assertTrue(all(r["isError"] for r in self.exercise(p, calls, 0)))

    def test_invenio_institutional_doi_isolation(self):
        for key, p in PROFILES.items():
            if p["kind"] != "invenio":
                continue
            with self.subTest(profile=key):
                calls = [("record", dict(id=identifier)) for identifier in ("wrong-scope", "abcde-fghij")]
                foreign, own = self.exercise(p, calls, 2)
                self.assertTrue(foreign["isError"])
                record = own["structuredContent"]["record"]
                self.assertEqual(record["doi"], p["prefix"] + "/fixture")
                self.assertEqual(record["url"], p["origin"] + "/records/abcde-fghij")

    def test_network_failures_and_cooldown(self):
        for key, p in PROFILES.items():
            with self.subTest(profile=key):
                calls = [("search", {"query":q + " fixture"}) for q in
                         ("redirect", "offline", "huge", "unreadable", "limit", "climate")]
                rows = self.exercise(p, calls, 5)
                self.assertTrue(all(r["isError"] for r in rows))
                for row, phrase in zip(rows, ("maintenance", "not available right now", "size limit", "readable JSON", "cooldown", "cooldown"), strict=True):
                    self.assertIn(phrase, row["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
