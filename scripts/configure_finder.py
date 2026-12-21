#!/usr/bin/env python3
"""Print a local read-only Finder configuration candidate; never install or run it."""
import argparse
import json
from pathlib import Path
import re

CLIENTS = ("claude-desktop", "cursor", "cline", "copilot", "vscode")
NAME = re.compile(r"finder-for-[a-z0-9]+(?:-[a-z0-9]+)*")
ROOT_MARKER = "${PLUGIN_ROOT}/"
RUNTIMES = {"node": "scripts/server.mjs", "python3": "runtime.py"}


def load(root, file):
    path = root / file
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Expected a small, regular manifest")
    return json.loads(path.read_text(encoding="utf-8"))


def configure(root, client):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Select a trusted package directory")
    root = root.resolve()
    meta = load(root, "plugin.json")
    name = meta.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64 or root.name != name:
        raise ValueError("Invalid Finder package name")
    manifest = load(root, "mcp.json")
    if set(manifest) - {"$schema", "mcpServers"} or set(manifest["mcpServers"]) != {name}:
        raise ValueError("Expected one local Finder server")
    server = manifest["mcpServers"][name]
    if set(server) - {"type", "command", "args", "cwd"} or server.get("type") != "stdio":
        raise ValueError("Unexpected server or credential fields")
    command = server.get("command")
    expected = RUNTIMES.get(command) if isinstance(command, str) else None
    if not expected or server.get("args") != [ROOT_MARKER + expected]:
        raise ValueError("Unverified runtime arguments")
    if server.get("cwd", "${PLUGIN_ROOT}") != "${PLUGIN_ROOT}":
        raise ValueError("Expected package-root working directory")
    runtime = root / expected
    if any(p.is_symlink() for p in [runtime, runtime.parent]) or not runtime.is_file() or not runtime.resolve().is_relative_to(root):
        raise ValueError("Unverified runtime path")
    # Fail closed on nonstandard packages. These are exact local executable
    # paths, not shell strings; no credentials, remote endpoints or auto-approval.
    entry = {"command": command, "args": [str(runtime)]}
    if client == "copilot":
        entry.update(type="local", tools=["*"])
    elif client == "vscode":
        entry.update(type="stdio")
        return {"servers": {name: entry}}
    elif client == "cline":
        entry.update(disabled=False, autoApprove=[])
    elif client not in CLIENTS:
        raise ValueError("Unsupported client")
    return {"mcpServers": {name: entry}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="Trusted local Finder package directory")
    parser.add_argument("--client", choices=CLIENTS, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(configure(args.package, args.client), indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Do not echo manifest values or paths (which can be private).
        parser.error("Invalid or unsupported Finder package; inspect its local manifests.")


if __name__ == "__main__":
    main()
