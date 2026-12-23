"""Check both catalogs, packaged paths and each local MCP server without network I/O."""
import json
import re
import shutil
import subprocess
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from repository_finders import DIRECTORY, ROOT, repository_entries
from sync_finders import sync


def read(path):
    return json.loads(path.read_text())


def examples(name, guide):
    """Run exactly the input objects that researchers copy from the guide."""
    key = name.removeprefix("finder-for-").replace("-", "_")
    blocks = re.findall(r"^```json\s*\n(.*?)\n```\s*$", guide, re.M | re.S)
    assert len(blocks) >= 3, (name, "missing research examples")
    for block in blocks:
        args = json.loads(block)
        if "changes" in args:
            operation = "edit_draft"
        elif "query" in args:
            operation = "search"
        elif "first" in args:
            operation = "compare"
        elif "format" in args:
            operation = "cite"
        else:
            operation = "record"
        if key == "zenodo":
            tool = {"search": "search_zenodo", "compare": "compare_zenodo_records",
                    "cite": "cite_zenodo_record", "edit_draft": "edit_draft_zenodo",
                    "record": "inspect_zenodo_record"}[operation]
        else:
            tool = key + "_" + operation
        yield tool, args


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
            python = cfg["command"] == "python3"
            assert (python and cfg["args"] == [var+"/runtime.py"]) or (
                cfg["command"] == "node" and cfg["args"] == [var+"/scripts/server.mjs"])
            assert (root / "skills" / name / "SKILL.md").is_file()
            if claude:
                continue
            def rpc(num, method, **params):
                return json.dumps(dict(jsonrpc="2.0", id=num, method=method, params=params)) + "\n"
            data = rpc(1,"initialize",protocolVersion="2025-06-18") + rpc(2,"tools/list")
            data += rpc(3,"tools/call",name="delete_private_record",arguments={})
            provider = name.removeprefix("finder-for-")
            directory = provider == DIRECTORY
            record = "university_record" if directory else provider.replace("-", "_") + "_record"
            if provider == "zenodo":
                data += rpc(4, "tools/call", name="inspect_zenodo_record", arguments={"record": "?"})
            else:
                data += rpc(4, "tools/call", name=record, arguments={"id": "?"})
            tool, args = {
                "harvard-dataverse": ("harvard_dataverse_record", {"id": "10.7910/DVN/TJCLKP"}),
                "figshare": ("figshare_record", {"id": "7504448.v3"}),
                "dryad": ("dryad_record", {"id": "10.5061/dryad.j1fd7"}),
                "zenodo": ("inspect_zenodo_record", {"record": "10916799"}),
                "pangaea": ("pangaea_search", {"query": "sea surface temperature", "limit": 1}),
                "mendeley-data": ("mendeley_data_search", {"query": "wind speed", "limit": 1}),
                DIRECTORY: ("find_repositories", {"query": "S4306402624"}),
            }[provider]
            data += rpc(5, "tools/call", name=tool, arguments=args)
            guide = (root / "README.md").read_text(encoding="utf-8")
            # university/check.py exercises the directory's provider-specific examples.
            cases = [] if directory else list(examples(name, guide))
            for i, (example_tool, inputs) in enumerate(cases, 6):
                data += rpc(i, "tools/call", name=example_tool, arguments=inputs)
            fixture = ROOT / "scripts/finder_fixture.mjs"
            # Launch an isolated install. A relative import outside the plugin must fail.
            with TemporaryDirectory() as tmp:
                install = shutil.copytree(root, Path(tmp) / name)
                command = ([sys.executable, "-I", "-B", str(ROOT / "scripts/finder_fixture.py"), str(install / "runtime.py")]
                           if python else ["node", "--import", str(fixture), str(install / "scripts/server.mjs")])
                p = subprocess.run(command,
                                   cwd=tmp, input=data, text=True, capture_output=True, check=True, timeout=8)
            # Replies arrive as they are ready. Match them by id, as MCP clients do.
            replies = sorted(map(json.loads, p.stdout.splitlines()), key=lambda r: r["id"])
            start, tools, denied, invalid, valid, *previews = replies
            assert start["result"]["serverInfo"]["version"] == read(root / "plugin.json")["version"]
            inventory = tools["result"]["tools"]
            assert len(inventory) == (3 if directory else 6 if provider == "zenodo" else 5)
            for item in inventory:
                assert f"`{item['name']}`" in guide, (name, item["name"], "missing tool reference")
            for i, ((example_tool, inputs), response) in enumerate(zip(cases, previews, strict=True), 6):
                assert response["id"] == i and not response["result"].get("isError"), (name, example_tool)
                preview = response["result"]["structuredContent"]
                assert preview and json.loads(response["result"]["content"][0]["text"]) == preview
                if "changes" in inputs:
                    assert preview["draft"]["title"] == inputs["changes"]["title"]
                    assert preview["source"]["citation"]["title"] == "Test citation"
                    assert preview["draftExports"]["ris"] and preview["draftExports"]["bibtex"]
            assert all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in inventory)
            assert denied["error"]["code"] == -32602 and invalid["result"]["isError"]
            content = valid["result"]["structuredContent"]
            if directory:
                assert content["total"] == 1 and content["results"][0]["name"] == "TUScholarShare"
                assert content["results"][0]["id"] == args["query"]
                print(name, len(inventory), "tools, exact directory lookup passed, unknown action and incomplete record request rejected")
                continue
            hit = content["record"] if "record" in content else content["records"][0]
            assert hit["title"] == "Test citation"
            print(name, len(inventory), "tools,", len(cases), "guide examples passed, unknown action and malformed identifier rejected")


if __name__ == "__main__":
    check()
