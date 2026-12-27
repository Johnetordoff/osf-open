"""Build deterministic distribution ZIPs. No account-specific files are included."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("review-study",)
SERVER = ("tools.json", "server.py", "osf_api.py", "plugin.json")


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def write_zip(destination, contents):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w") as package:
        for name, data in sorted(contents.items()):
            if name.endswith(".json"):
                json.loads(data)
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(destination) as artifact:
        if artifact.testzip() or artifact.namelist() != sorted(contents):
            raise RuntimeError("Invalid plugin archive")
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    print(digest, destination)
    return f"{digest}  {destination.name}\n"


def read(name):
    return (ROOT / name).read_bytes()


def portable():
    files = (*SERVER, "mcp.json", "LICENSE", "README.md", "assets/icon.png", "assets/icon-dark.png",
             *(f"skills/{name}/SKILL.md" for name in SKILLS))
    return {name: read(name) for name in files}


def skill_files():
    # Each skill can operate independently in a cloud client without a local MCP process.
    files = {}
    for name in SKILLS:
        path = f"skills/{name}/"
        files[path + "SKILL.md"] = read(path + "SKILL.md") + read("claude/lookup.md")
        files[path + "scripts/osf.py"] = read("claude/osf.py")
        for item in SERVER:
            files[path + "scripts/" + item] = read(item)
    return files


def claude_plugin(plugin):
    manifest = {k: plugin[k] for k in ("name", "version", "author", "description", "license", "repository")}
    manifest["network"] = {"hosts": ["api.osf.io"]}
    # Claude Code can launch the stdio tools. Chat and Duet can use the skill scripts.
    mcp = {"mcpServers": {"osf-open": {
        "command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/skills/review-study/scripts/server.py"]
    }}}
    return {".claude-plugin/plugin.json": encode(manifest), ".mcp.json": encode(mcp),
            "README.md": read("claude/README.md"), ".claude-plugin/icon.png": read("assets/icon.png"),
            "LICENSE": read("LICENSE"), **skill_files()}


def desktop(plugin):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(ROOT / "scripts/build_worker.py"), tmp], check=True)
        worker = (Path(tmp) / "index.js").read_bytes()
    tools = json.loads(read("tools.json"))
    manifest = {
        "manifest_version": "0.3", "name": plugin["name"], "display_name": "OSF Open",
        "version": plugin["version"], "author": plugin["author"], "license": plugin["license"],
        "description": "Look up public OSF research, contributor credits, files and registrations.",
        "homepage": plugin["repository"], "icon": "icon.png",
        "server": {"type": "node", "entry_point": "server/stdio.mjs",
                   "mcp_config": {"command": "node", "args": ["${__dirname}/server/stdio.mjs"]}},
        "tools": [{"name": t["name"], "description": t["description"]} for t in tools],
        "compatibility": {"runtimes": {"node": ">=20.0.0"}}
    }
    return {"manifest.json": encode(manifest), "icon.png": read("assets/icon.png"), "LICENSE": read("LICENSE"),
            "server/worker.mjs": worker, "server/stdio.mjs": read("claude/stdio.mjs")}


def build(destination, release=False):
    checks = write_zip(destination, portable())
    if release:
        plugin = json.loads(read("plugin.json"))
        target = destination.parent
        checks += write_zip(target / "osf-open-claude.zip", claude_plugin(plugin))
        checks += write_zip(target / "osf-open.mcpb", desktop(plugin))
        checks += write_zip(target / "osf-open-chat.zip", {
            "plugin.json": encode(plugin), "LICENSE": read("LICENSE"),
            "assets/icon.png": read("assets/icon.png"), "assets/icon-dark.png": read("assets/icon-dark.png"), **skill_files()
        })
        (target / "SHA256SUMS").write_text(checks, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=ROOT / "dist/osf-open.zip")
    parser.add_argument("--release", action="store_true", help="Build all variants. Requires Node 24.")
    args = parser.parse_args()
    build(args.path, args.release)
