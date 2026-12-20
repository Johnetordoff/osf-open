"""Exercise the actual release files from an unrelated directory without network access."""
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
PORTABLE = "osf-open.zip"
CLAUDE = "osf-open-claude.zip"
CHAT = "osf-open-chat.zip"
DESKTOP = "osf-open.mcpb"
TOOLS = json.loads((ROOT / "tools.json").read_text())
PLUGIN = json.loads((ROOT / "plugin.json").read_text())
SKILLS = ("review-study",)


def build(folder):
    subprocess.run([sys.executable, str(ROOT / "scripts/package.py"), "--release",
                    str(folder / PORTABLE)], check=True, capture_output=True, timeout=30)


def frame(method, **params):
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})


@unittest.skipUnless(shutil.which("node"), "release builds need Node.js")
class TestRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="osf test ")
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        cls.dist = cls.base / "dist"
        build(cls.dist)
        cls.roots = {}
        for name in (PORTABLE, CLAUDE, CHAT, DESKTOP):
            cls.roots[name] = cls.base / name
            with ZipFile(cls.dist / name) as bundle:
                bundle.extractall(cls.roots[name])

    def test_current_installation_docs_exclude_retired_archives_and_prompts(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        install = (ROOT / "clients/INSTALL.md").read_text(encoding="utf-8")
        for text in (readme, install):
            self.assertNotIn("Guess the Study", text)
            for archive in (PORTABLE, CLAUDE, CHAT):
                self.assertNotIn("/downloads/" + archive, text)

    def test_marketplaces_match_the_local_review_skill_and_pinned_archives(self):
        for script in ("marketplace.py", "openai_marketplace.py"):
            with self.subTest(script=script):
                result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / script), "--check"],
                                        cwd=self.base, text=True, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_documented_local_guides_exist(self):
        for doc in ("README.md", "clients/INSTALL.md", "chatgpt/README.md", "claude/README.md"):
            page = ROOT / doc
            for link in re.findall(r"\]\(([^\s)#]+)", page.read_text(encoding="utf-8")):
                if "://" not in link and not link.startswith(("mailto:", "/")):
                    with self.subTest(doc=doc, link=link):
                        self.assertTrue((page.parent / link).exists())

    def test_digests_and_byte_reproducibility(self):
        second = self.base / "second build"
        build(second)
        checks = (self.dist / "SHA256SUMS").read_text().splitlines()
        self.assertEqual({line.split()[1] for line in checks}, set(self.roots))
        for line in checks:
            digest, name = line.split()
            data = (self.dist / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            self.assertEqual(data, (second / name).read_bytes())

    def test_archives_exclude_host_bindings_and_secrets(self):
        for name in self.roots:
            with ZipFile(self.dist / name) as bundle:
                for item in bundle.namelist():
                    self.assertFalse(Path(item).is_absolute() or ".." in Path(item).parts)
                    self.assertNotIn(Path(item).name, (".app.json", ".env", "credentials", "config"))
                    self.assertNotIn(b"plugin_asdk_app_sites_", bundle.read(item))
                    self.assertNotIn(b"chatgpt.site", bundle.read(item))

    def test_desktop_manifest(self):
        root = self.roots[DESKTOP]
        manifest = json.loads((root / "manifest.json").read_text())
        self.assertEqual(manifest["version"], PLUGIN["version"])
        self.assertEqual([t["name"] for t in manifest["tools"]], [t["name"] for t in TOOLS])
        self.assertTrue((root / manifest["icon"]).is_file())
        self.assertTrue((root / manifest["server"]["entry_point"]).is_file())

    def test_claude_manifest(self):
        root = self.roots[CLAUDE]
        manifest = json.loads((root / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["network"], {"hosts": ["api.osf.io"]})
        self.assertEqual(manifest["version"], PLUGIN["version"])
        self.assertTrue((root / ".claude-plugin/icon.png").is_file())

    def test_chat_plugins_have_only_the_research_review_skill(self):
        for name in (PORTABLE, CLAUDE, CHAT):
            paths = {p.relative_to(self.roots[name]).as_posix()
                     for p in self.roots[name].rglob("*") if p.is_file()}
            self.assertFalse(any("guess-the-study" in path for path in paths))
            path = Path("skills/review-study/SKILL.md")
            self.assertTrue((self.roots[name] / path).read_text().startswith(
                (ROOT / path).read_text()))
            for file in paths:
                data = (self.roots[name] / file).read_bytes().lower()
                self.assertNotIn(b"guess the study", data)

    def launch(self, name, messages):
        root = self.roots[name]
        if name == DESKTOP:
            config = json.loads((root / "manifest.json").read_text())["server"]["mcp_config"]
            var = "${__dirname}"
        else:
            path = ".mcp.json" if name == CLAUDE else "mcp.json"
            var = "${CLAUDE_PLUGIN_ROOT}" if name == CLAUDE else "${PLUGIN_ROOT}"
            config = json.loads((root / path).read_text())["mcpServers"]["osf-open"]
        cmd = [config["command"]] + [arg.replace(var, str(root)) for arg in config["args"]]
        proc = subprocess.run(cmd, cwd=self.base, check=True, text=True, capture_output=True,
                              input="\n".join(messages) + "\n", timeout=10)
        return [json.loads(s) for s in proc.stdout.splitlines()]

    def test_real_stdio_entry_points(self):
        for name in (PORTABLE, CLAUDE, DESKTOP):
            with self.subTest(name=name):
                init, tools = self.launch(name, [
                    frame("initialize", protocolVersion="2025-11-25"),
                    '{"jsonrpc":"2.0","method":"notifications/initialized"}', frame("tools/list")])
                self.assertEqual(init["result"]["serverInfo"]["version"], PLUGIN["version"])
                self.assertEqual(init["result"]["protocolVersion"], "2025-11-25")
                self.assertEqual(tools["result"]["tools"], TOOLS)

    def test_invalid_messages_and_recovery(self):
        for name in (PORTABLE, CLAUDE, DESKTOP):
            with self.subTest(name=name):
                responses = self.launch(name, [
                    "{", "x" * 70000, frame("tools/call", name="write", arguments={}),
                    frame("tools/call", name="osf_fetch", arguments={
                        "kind": "project", "identifier": "https://osf.io/abc12/?view_only=secret"}),
                    frame("ping")])
                self.assertEqual([r["error"]["code"] for r in responses[:3]], [-32700, -32600, -32602])
                self.assertTrue(responses[3]["result"]["isError"])
                self.assertNotIn("secret", str(responses))
                self.assertEqual(responses[4]["result"], {})

    def test_cloud_helpers_reject_unsafe_requests(self):
        for name in (CLAUDE, CHAT):
            script = self.roots[name] / "skills/review-study/scripts/osf.py"
            for raw in ("{", "x" * 65537, '{"name":"write","arguments":{}}',
                        '{"name":"osf_fetch","arguments":{"kind":"project","identifier":"../secret"}}'):
                response = subprocess.run([sys.executable, str(script)], cwd=self.base, input=raw,
                                          text=True, capture_output=True, timeout=5)
                self.assertEqual(response.returncode, 1)
                self.assertIn("error", json.loads(response.stdout))
                self.assertNotIn("secret", response.stdout)

    def test_each_cloud_skill_is_self_contained(self):
        # Execute in isolation with only the network boundary replaced by a fixture.
        stub = """
import runpy, sys
sys.path.insert(0, 'scripts')
import osf_api
def fixture(path):
    assert path == 'preprints/abc12_v1/'
    return {'data': {'id': 'abc12_v1', 'type': 'preprints',
            'attributes': {'public': True, 'title': 'Café study'}}}
osf_api._read = fixture
runpy.run_path('scripts/osf.py', run_name='__main__')
"""
        raw = json.dumps({"name": "osf_fetch", "arguments": {"kind": "preprint", "identifier": "abc12_v1"}})
        for name in (CHAT, CLAUDE):
            for skill in SKILLS:
                path = self.roots[name] / "skills" / skill
                proc = subprocess.run([sys.executable, "-I", "-c", stub], cwd=path, check=True,
                                      text=True, capture_output=True, input=raw, timeout=5)
                self.assertEqual(json.loads(proc.stdout)["title"], "Café study")


if __name__ == "__main__":
    unittest.main()
