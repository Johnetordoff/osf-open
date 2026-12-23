"""Offline regression: stdio framing, safe config generation, and recovery."""
import gzip
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/"scripts"))
from configure_finder import configure, CLIENTS, deepseek_namespace
RUNTIME = ROOT / "scripts/finders/runtime.mjs"
CORE = ROOT / "scripts/finders/finder_core.py"
DIRECTORY = ROOT / "plugins/finder-for-university-repositories"


def entry_for(config, client, name):
    if client == "deepseek-harness":
        patch = config[0]["insert"][0]
        assert patch["name"] == "@deepseek-ai/dsh-mcp-client"
        assert patch["config"]["serverName"] == deepseek_namespace(name) and patch["config"]["transport"] == "stdio"
        assert patch["config"]["reconnect"] == {"enabled": False}
        assert patch["config"]["failOnStartupError"] is True
        assert patch["config"]["startupTimeoutMs"] == 15000
        return patch["config"]
    if client == "opencode":
        entry = config["mcp"]["servers"][name]
        assert entry["type"] == "local" and entry["codemode"] is False
        return {"command": entry["command"][0], "args": entry["command"][1:]}
    return config["servers" if client == "vscode" else "mcpServers"][name]


def ping(i):
    return json.dumps({"jsonrpc":"2.0","id":i,"method":"ping"}).encode()


class Hardening(unittest.TestCase):
    def test_deepseek_namespace_limit(self):
        names = ["finder-for-zenodo", "finder-for-university-repositories",
                 "finder-for-university-repositories-east",
                 "finder-for-university-repositories-west",
                 "finder-for-" + "a" * 21, "finder-for-" + "a" * 22,
                 "finder-for-" + "b" * 53]
        values=[]
        with tempfile.TemporaryDirectory() as tmp:
            for name in names:
                root=Path(tmp)/name
                (root/"scripts").mkdir(parents=True)
                (root/"scripts/server.mjs").write_text("// fixture\n")
                (root/"plugin.json").write_text(json.dumps({"name": name}))
                (root/"mcp.json").write_text(json.dumps({"mcpServers": {
                    name: {"type": "stdio", "command": "node", "args": ["${PLUGIN_ROOT}/scripts/server.mjs"]}}}))
                cfg=configure(root, "deepseek-harness")
                mapped=entry_for(cfg, "deepseek-harness", name)["serverName"]
                self.assertRegex(mapped,r"^[A-Za-z0-9_-]{1,32}$")
                self.assertEqual(mapped,entry_for(configure(root,"deepseek-harness"),"deepseek-harness",name)["serverName"])
                self.assertEqual(cfg[0]["insert"][0]["config"]["cwd"],str(root.resolve()))
                self.assertEqual(cfg[0]["insert"][0]["id"],"mcp-"+mapped)
                if len(name)<=32:
                    self.assertEqual(mapped,name)
                else:
                    self.assertTrue(mapped.startswith("fndr-"))
                values.append(mapped)
                # Other native clients keep the complete original package name.
                self.assertIn(name,configure(root,"gemini-cli")["mcpServers"])
        self.assertEqual(len(values),len(set(values)))

    def check_frames(self, cmd):
        invalid_utf8 = b'{"jsonrpc":"2.0","id":"\xff","method":"ping"}'
        oversize = b' ' * (1024 * 1024) + ping(90)
        payload = ping(1) + b'\r\n' + invalid_utf8 + b'\n' + oversize + b'\n' + ping(2)
        result = subprocess.run(cmd, input=payload, capture_output=True, timeout=15, check=True)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([row["id"] for row in rows], [1, None, None, 2])
        self.assertEqual([rows[i]["error"]["code"] for i in (1,2)], [-32700,-32700])
        self.assertEqual(rows[0]["result"], {})
        self.assertEqual(rows[-1]["result"], {})
        self.assertNotIn(b'\xff', result.stdout)

    def test_shared_runtime(self):
        runner = f'import {{serve}} from {json.dumps(RUNTIME.as_uri())}; await serve({{serverInfo:{{name:"fixture"}}, tools:[],invoke:()=>{{throw Error("unexpected")}},errorMessage:()=>""}});'
        self.check_frames(["node","--input-type=module","-e",runner])
        for p in ROOT.glob("plugins/finder-for-*/scripts/runtime.mjs"):
            self.assertEqual(p.read_bytes(), RUNTIME.read_bytes(), p.name)

    def test_shared_python_core(self):
        runner = ("import sys; sys.path.insert(0, sys.argv[1]); import finder_core as c; "
                  "c.serve({'serverInfo': {'name': 'fixture'}, 'tools': [], 'invoke': None, 'errorMessage': None})")
        self.check_frames([sys.executable, "-I", "-B", "-c", runner, str(CORE.parent)])
        copies = list(ROOT.glob("plugins/finder-for-*/scripts/finder_core.py"))
        self.assertEqual(len(copies), 5)
        for p in copies:
            self.assertEqual(p.read_bytes(), CORE.read_bytes(), p.parent.parent.name)

    def test_university_runtime(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / DIRECTORY.name
            shutil.copyfile(DIRECTORY / "runtime.py", target / "runtime.py")
            shutil.copyfile(DIRECTORY / "plugin.json", target / "plugin.json")
            (target / "data").mkdir()
            # No actual repository calls are made; synthetic minimal index.
            (target / "data/sources.json.gz").write_bytes(gzip.compress(b'[{"id":"S123","name":"Fixture","institution":"Fixture","url":"https://example.invalid"}]'))
            self.check_frames([sys.executable, "-I", "-B", str(target / "runtime.py")])

    def test_institutional_runtime(self):
        spec = importlib.util.spec_from_file_location("institutional_build", ROOT/"institutional-finders/build.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            mod.build(d)
            targets = list(Path(d).glob("*/runtime.py"))
            self.assertEqual(len(targets), len(mod.PROFILES))
            for path in targets:
                with self.subTest(path=path.parent.name):
                    self.check_frames([sys.executable, "-I", "-B", str(path)])

    def test_science_runtime(self):
        self.check_frames([sys.executable,"-I","-B",str(ROOT/"addons/science-finders/finder.py"),"osti"])

    def test_catalog_metadata(self):
        import re
        from html.parser import HTMLParser
        page=(ROOT/"marketing/index.html").read_text(encoding="utf-8")
        data=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',page).group(1))
        self.assertEqual(len(data["itemListElement"]),8)
        self.assertEqual(page.count("<h1>"),1)
        for item in data["itemListElement"]:
            self.assertIn(item["name"],page)
            self.assertIn(item["url"],page)
        class Links(HTMLParser):
            def handle_starttag(self,t,attrs):
                if t=="a":
                    assert dict(attrs).get("href","").startswith(("https://","#"))
        Links().feed(page)

    def test_configs_and_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"finder-for-fixture"
            (root/"scripts").mkdir(parents=True)
            (root/"scripts/server.mjs").write_text("// fixture\n")
            (root/"plugin.json").write_text(json.dumps({"name":root.name}))
            path=root/"mcp.json"
            server={"type":"stdio","command":"node","args":["${PLUGIN_ROOT}/scripts/server.mjs"],"cwd":"${PLUGIN_ROOT}"}
            def write(entry):
                path.write_text(json.dumps({"mcpServers":{root.name:entry}}))
            write(server)
            for client in CLIENTS:
                config=configure(root,client)
                entry=entry_for(config,client,root.name)
                self.assertEqual(entry["args"],[str(root/"scripts/server.mjs")])
                self.assertEqual(entry["command"],"node")
                self.assertNotIn("env",entry)
                if client=="cline":
                    self.assertEqual(entry["autoApprove"],[])
                if client=="claude-code":
                    self.assertEqual(entry["type"],"stdio")
                if client=="gemini-cli":
                    self.assertIs(entry["trust"],False)
            for patch in ({"command":"bash"}, {"args":["-e","secret"]}, {"env":{"TOKEN":"secret"}},
                          {"cwd":"/tmp"},{"args":["${PLUGIN_ROOT}/../other.mjs"]},{"type":"http"}):
                write({**server,**patch})
                with self.assertRaises(ValueError):
                    configure(root,"cursor")
            # Reject duplicate JSON names rather than silently taking the last value.
            path.write_text('{"mcpServers": {"'+root.name+'": {"type":"http"}}, "mcpServers": '+json.dumps({root.name:server})+'}')
            with self.assertRaises(ValueError):
                configure(root,"cursor")
            for document in (None, [], {"mcpServers":None}, {"mcpServers":[root.name]},
                             {"mcpServers":{root.name:None}}, {"mcpServers":{root.name:"node"}}):
                path.write_text(json.dumps(document))
                with self.assertRaises(ValueError):
                    configure(root,"cursor")
            path.write_text('{"mcpServers": '+json.dumps({root.name:server})+', "$schema":NaN}')
            with self.assertRaises(ValueError):
                configure(root,"cursor")
            meta=root/"plugin.json"
            meta.write_text("[]")
            with self.assertRaises(ValueError):
                configure(root,"cursor")
            meta.write_text(json.dumps({"name":root.name}))
            write(server)
            relocated=Path(d)/"${FINDER_ROOT}"/root.name
            relocated.parent.mkdir()
            shutil.copytree(root,relocated)
            for client in CLIENTS:
                with self.assertRaises(ValueError):
                    configure(relocated,client)
            (root/"scripts/server.mjs").unlink()
            (root/"scripts/server.mjs").symlink_to(Path(d)/"outside.mjs")
            with self.assertRaises(ValueError):
                configure(root,"cursor")

    def test_real_config_entrypoints(self):
        # Executes the exact command extracted from every generated config.
        # This is transport-level subprocess QA, not native-host or provider QA.
        root=ROOT/"plugins/finder-for-zenodo"
        methods=[
            {"id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"config-qa","version":"1"}}},
            {"method":"notifications/initialized"},
            {"id":2,"method":"tools/list"},
            {"id":3,"method":"tools/call","params":{"name":"search_zenodo","arguments":{}}},
            {"id":4,"method":"ping"},
        ]
        data="".join(json.dumps({"jsonrpc":"2.0",**m})+"\n" for m in methods)
        expected=None
        for client in CLIENTS:
            with self.subTest(client=client):
                entry=entry_for(configure(root,client),client,root.name)
                proc=subprocess.run([entry["command"],*entry["args"]],input=data,text=True,
                                    cwd=entry.get("cwd"),
                                    capture_output=True,check=True,timeout=15)
                rows=[json.loads(line) for line in proc.stdout.splitlines()]
                self.assertEqual([r["id"] for r in rows],[1,2,3,4])
                self.assertEqual(rows[0]["result"]["serverInfo"]["name"],root.name)
                tools=rows[1]["result"]["tools"]
                self.assertEqual(len(tools),6)
                self.assertTrue(all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in tools))
                self.assertTrue(rows[2]["result"]["isError"])
                self.assertEqual(rows[3]["result"],{})
                names={t["name"] for t in tools}
                if expected is None:
                    expected=names
                self.assertEqual(names,expected)


if __name__=="__main__":
    unittest.main()
