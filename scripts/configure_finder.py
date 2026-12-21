#!/usr/bin/env python3
"""Print a local read-only Finder configuration candidate; never install or run it."""
import argparse
import hashlib
import json
from pathlib import Path
import re

CLIENTS = ("claude-desktop", "cursor", "cline", "copilot", "vscode",
           "deepseek-harness", "opencode", "continue",
           "claude-code", "gemini-cli", "antigravity")
NAME = re.compile(r"finder-for-[a-z0-9]+(?:-[a-z0-9]+)*")
ROOT_MARKER = "${PLUGIN_ROOT}/"
RUNTIMES = {"node": "scripts/server.mjs", "python3": "runtime.py"}


def deepseek_namespace(name):
    # DeepSeek's native serverName is limited to 32 characters. All original
    # Finder names start with "finder-for-"; the reserved fndr- prefix cannot
    # collide with an unchanged short name. Do not truncate distinct names.
    return name if len(name) <= 32 else "fndr-" + hashlib.sha256(name.encode("ascii")).hexdigest()[:27]


def unique_object(pairs):
    # Avoid relying on a last-key-wins interpretation of executable settings.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


def load(root, file):
    path = root / file
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Expected a small, regular manifest")
    def reject_constant(_value):
        raise ValueError("Non-JSON manifest constant")
    document = json.loads(path.read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object, parse_constant=reject_constant)
    if not isinstance(document, dict):
        raise ValueError("Expected a JSON object")
    return document


def configure(root, client):
    if client not in CLIENTS:
        raise ValueError("Unsupported client")
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Select a trusted package directory")
    root = root.resolve()
    meta = load(root, "plugin.json")
    name = meta.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64 or root.name != name:
        raise ValueError("Invalid Finder package name")
    manifest = load(root, "mcp.json")
    servers = manifest.get("mcpServers")
    if (set(manifest) - {"$schema", "mcpServers"} or
            not isinstance(servers, dict) or set(servers) != {name}):
        raise ValueError("Expected one local Finder server")
    server = servers[name]
    if (not isinstance(server, dict) or set(server) - {"type", "command", "args", "cwd"}
            or server.get("type") != "stdio"):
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
    # Several client settings formats expand variable placeholders. Reject
    # ambiguous paths rather than emitting a different executable at import.
    if "$" in str(runtime) or any(ord(c) < 32 or ord(c) == 127 for c in str(runtime)):
        raise ValueError("Ambiguous runtime path")
    # Fail closed on nonstandard packages. These are exact local executable
    # paths, not shell strings; no credentials, remote endpoints or auto-approval.
    entry = {"command": command, "args": [str(runtime)]}
    if client == "deepseek-harness":
        # Cordis patch: JSON is valid YAML syntax. Use the native local
        # MCP client, not a remote Study Ledger route or model API.
        namespace = deepseek_namespace(name)
        return [{"insert": [{"id": "mcp-" + namespace, "name": "@deepseek-ai/dsh-mcp-client",
                             "config": {"serverName": namespace, "transport": "stdio",
                                        "cwd": str(root),
                                        "startupTimeoutMs": 15000, "failOnStartupError": True,
                                        "reconnect": {"enabled": False}, **entry}}]}]
    if client == "opencode":
        # OpenCode v2 uses mcp.servers. Leave code mode off so read-only
        # tool discovery is explicit. No automatic approvals or remote auth.
        return {"$schema": "https://opencode.ai/config.json",
                "mcp": {"servers": {name: {"type": "local", "command": [command, str(runtime)],
                                            "codemode": False}}}}
    # Continue supports the standard JSON mcpServers form in .continue/mcpServers.
    if client == "copilot":
        entry.update(type="local", tools=["*"])
    elif client == "claude-code":
        entry.update(type="stdio")
    elif client == "gemini-cli":
        # Explicitly keep tool-call confirmation on.
        entry.update(trust=False)
    elif client == "vscode":
        entry.update(type="stdio")
        return {"servers": {name: entry}}
    elif client == "cline":
        entry.update(disabled=False, autoApprove=[])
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
