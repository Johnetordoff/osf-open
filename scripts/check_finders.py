"""Check both catalogs, packaged paths and each local MCP server without network I/O."""
import json
import shutil
import subprocess
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from repository_finders import ROOT, repository_entries
from sync_finders import sync


def read(path):
    return json.loads(path.read_text())


def check():
    sync(check=True)
    for claude, catalog in [(False, ".agents/plugins/marketplace.json"), (True, ".claude-plugin/marketplace.json")]:
        index = read(ROOT / catalog)["plugins"]
        for entry in repository_entries(claude):
            assert index.count(entry) == 1
            name = entry["name"]
            root = ROOT / "plugins" / name
            meta = read(root / "plugin.json")["extensions"]["com.openai"]["interface"]
            assert 0 < len(meta["shortDescription"]) <= 30
            assert meta["brandColor"] == "#244F45" and meta["brandColorDark"] == "#8FD3BA"
            assert meta["defaultPrompt"]
            assert meta["logo"] != meta["logoDark"]
            for key in ("logo", "logoDark", "composerIcon", "composerIconDark"):
                path = (root / meta[key]).resolve()
                image = path.read_bytes()
                assert path.is_relative_to(root) and image.startswith(b"\x89PNG")
                assert struct.unpack(">II", image[16:24]) == (512, 512)
                assert len(image) < 5 * 1024 * 1024
            cfg = read(root / (".mcp.json" if claude else "mcp.json"))["mcpServers"][name]
            var = "$"+"{"+("CLAUDE_" if claude else "")+"PLUGIN_ROOT}"
            assert cfg["command"] == "node" and cfg["args"] == [var+"/scripts/server.mjs"]
            assert (root / "skills" / name / "SKILL.md").is_file()
            if claude:
                continue
            def rpc(num, method, **params):
                return json.dumps(dict(jsonrpc="2.0", id=num, method=method, params=params)) + "\n"
            data = rpc(1,"initialize",protocolVersion="2025-06-18") + rpc(2,"tools/list")
            data += rpc(3,"tools/call",name="delete_private_record",arguments={})
            data += rpc(4,"tools/call",name="inspect_zenodo_record" if name=="finder-for-zenodo" else name[11:].replace("-","_")+"_record",arguments={"record":"?"} if name=="finder-for-zenodo" else {"id":"?"})
            tool, args = {
                "harvard-dataverse": ("harvard_dataverse_record", {"id": "10.7910/DVN/TJCLKP"}),
                "figshare": ("figshare_record", {"id": "7504448.v3"}),
                "dryad": ("dryad_record", {"id": "10.5061/dryad.j1fd7"}),
                "zenodo": ("inspect_zenodo_record", {"record": "10916799"}),
                "pangaea": ("pangaea_search", {"query": "sea surface temperature", "limit": 1}),
                "mendeley-data": ("mendeley_data_search", {"query": "wind speed", "limit": 1}),
            }[name.removeprefix("finder-for-")]
            data += rpc(5, "tools/call", name=tool, arguments=args)
            fixture = ROOT / "scripts/finder_fixture.mjs"
            # Launch an isolated install. A relative import outside the plugin must fail.
            with TemporaryDirectory() as tmp:
                install = shutil.copytree(root, Path(tmp) / name)
                p = subprocess.run(["node", "--import", str(fixture), str(install / "scripts/server.mjs")],
                                   cwd=tmp, input=data, text=True, capture_output=True, check=True, timeout=8)
            start, tools, denied, invalid, valid = map(json.loads,p.stdout.splitlines())
            assert start["result"]["serverInfo"]["version"] == read(root / "plugin.json")["version"]
            inventory = tools["result"]["tools"]
            assert len(inventory) == (6 if name=="finder-for-zenodo" else 5)
            guide = (root / "README.md").read_text(encoding="utf-8")
            for item in inventory:
                assert chr(96) + item["name"] + chr(96) in guide, (name, item["name"], "missing tool reference")
            assert all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in inventory)
            assert denied["error"]["code"] == -32602 and invalid["result"]["isError"]
            content = valid["result"]["structuredContent"]
            hit = content["record"] if "record" in content else content["records"][0]
            assert hit["title"] == "Test citation"
            print(name, len(inventory), "tools, unknown action and malformed identifier rejected")


if __name__ == "__main__":
    check()
