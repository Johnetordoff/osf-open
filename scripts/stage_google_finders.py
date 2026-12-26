#!/usr/bin/env python3
"""Stage local Gemini CLI / Antigravity Finder candidates; never publishes.
Uses the source package's existing portable stdio MCP config, not a new backend.
"""
import argparse
import json
import re
import shutil
from pathlib import Path

NAME = re.compile(r"finder-for-[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?$")
ALLOWED_COMMAND = {"node", "python3"}
RUNTIME_NAMES = ("scripts", "data", "assets", "skills", "runtime.py",
                 "profiles.json", "locales.json", "README.md", "LICENSE")

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def validate_relative(value, root, variable):
    if value == "${PLUGIN_ROOT}":
        return variable
    if value.startswith("${PLUGIN_ROOT}/"):
        rel = Path(value[len("${PLUGIN_ROOT}/"):])
        if rel.is_absolute() or ".." in rel.parts or not rel.parts or not (root / rel).is_file():
            raise ValueError("Unverified runtime file")
        return variable + "/" + rel.as_posix()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value):
        raise ValueError("Unexpected literal runtime argument")
    return value

def make_configs(root):
    meta = load(root / "plugin.json")
    config = load(root / "mcp.json")
    name, version, desc = meta["name"], meta["version"], meta["description"]
    if not NAME.fullmatch(name) or not VERSION.fullmatch(version) or not desc.strip():
        raise ValueError("Invalid Finder identity")
    servers = config["mcpServers"]
    if set(servers) != {name}:
        raise ValueError("Expected exactly one matching Finder server")
    server = servers[name]
    if set(server) - {"type", "command", "args", "cwd"}:
        raise ValueError("Unsupported server field; do not copy credentials or environment")
    if server.get("type") != "stdio" or server.get("command") not in ALLOWED_COMMAND:
        raise ValueError("Only qualified portable local runtimes are supported")
    args = server["args"]
    if not isinstance(args,list) or not args or not args[0].startswith("${PLUGIN_ROOT}/"):
        raise ValueError("Expected packaged runtime file")
    if server.get("cwd", "${PLUGIN_ROOT}") != "${PLUGIN_ROOT}":
        raise ValueError("Expected package-root working directory")
    gemini = {"name":name,"version":version,"description":desc,"mcpServers":{name:{
        "command":server["command"],"args":[validate_relative(a,root,"${extensionPath}") for a in args],
        "cwd":"${extensionPath}"}}}
    # Native Antigravity config works even when portable-plugin support is off.
    # A short server key prevents doubled namespaces from hiding long tools.
    portable = {"$schema":"https://antigravity.google/schemas/v1/plugin.json",
        "name":name,"version":version,"description":desc,"author":{"name":"John Tordoff"},
        "license":"MIT","repository":"https://github.com/Johnetordoff/osf-open"}
    if "extensions" in meta:
        portable["extensions"] = meta["extensions"]
    interface = meta.get("extensions",{}).get("com.openai",{}).get("interface",{})
    title = interface.get("displayName", meta.get("displayName"))
    if (not isinstance(title, str) or not title.strip() or title != title.strip()
            or title.islower() or re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+", title)):
        raise ValueError("A capitalized product title is required before staging")
    portable["displayName"] = title
    prompts = interface.get("defaultPrompt", [])
    if isinstance(prompts, list) and prompts:
        portable["suggestedPrompts"] = prompts[:3]
    if (root / "assets/icon.png").is_file():
        portable["logo"] = "assets/icon.png"
    native_args = [validate_relative(a,root,"${PLUGIN_ROOT}") for a in args]
    university_runtime = root / "runtime.py"
    if (name != "finder-for-university-repositories" and
            (root / "data/sources.json.gz").is_file() and
            university_runtime.is_file() and
            "--antigravity-tool-aliases" in university_runtime.read_text(encoding="utf-8")):
        native_args.append("--antigravity-tool-aliases")
    mcp = {"mcpServers":{"r":{"command":server["command"],
        "args":native_args,"cwd":"${PLUGIN_ROOT}"}}}
    return name, gemini, portable, mcp

def stage(root, output):
    name, gemini, portable, mcp = make_configs(root)
    # Avoid copying secret files or entire project checkouts. Only runtime/support
    # entries explicitly used by these local repository packages are included.
    target = output / name
    if target.exists():
        raise FileExistsError(target)
    sources = [root / rel for rel in RUNTIME_NAMES if (root / rel).exists()]
    for source in sources:
        if source.is_symlink() or (source.is_dir() and any(p.is_symlink() for p in source.rglob("*"))):
            raise ValueError("Symlinks are not permitted in staging")
    target.mkdir(parents=True)
    for source in sources:
        dest = target / source.name
        if source.is_dir():
            shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env*", "*.sqlite*"))
        else:
            shutil.copyfile(source, dest)
    if not (target / "README.md").is_file():
        raise ValueError("Missing user guide")
    dump(target / "gemini-extension.json", gemini)
    dump(target / "plugin.json", portable)
    dump(target / "mcp_config.json", mcp)
    if "--antigravity-tool-aliases" in mcp["mcpServers"]["r"]["args"]:
        note = ("\n\nGoogle compatibility: Antigravity exposes the short names "
                "`repo_search` and `repo_record` for these same read-only actions. "
                "Gemini CLI continues to use the canonical names; consult tools/list. "
                "No source scope, inputs, outputs or permissions change.\n")
        for guide in [target / "README.md", *target.glob("skills/*/SKILL.md")]:
            if guide.is_file():
                with guide.open("a", encoding="utf-8") as stream:
                    stream.write(note)
    (target / "STAGING.md").write_text(
        "# Development candidate — not approved for a gallery\n\n"
        "This package keeps local stdio and the original public-source tools. "
        "It deliberately collects no adoption metrics. Do not publish until the "
        "Finder and analytics release gates are satisfied. Verify native host "
        "installation, actual tool discovery, a bounded live search and exact "
        "record lookup, recovery, documentation links and provider terms. "
        "No new remote route or registry listing is implied.\n", encoding="utf-8")
    return target

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("packages",nargs="+",type=Path)
    a=p.parse_args()
    if a.output.exists():
        p.error("Choose a new output directory")
    for root in a.packages:
        print(stage(root.resolve(),a.output.resolve()))

if __name__ == "__main__":
    main()

