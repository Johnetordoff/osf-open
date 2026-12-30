#!/usr/bin/env python3
"""Build the local MCP gateway registry from portable stdio configurations.

Generation starts each child only long enough to perform MCP initialize and
tools/list.  It makes no tool calls, sends no model prompt and keeps the child
environment free of inherited credential variables.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "plugin-index" / "index.json"
OUTPUT = ROOT / "local-gateway" / "registry.json"
ALLOWED_COMMANDS = {"python3"}
SECRET_MARKERS = ("TOKEN", "SECRET", "PASSWORD", "API_KEY", "AUTH", "COOKIE", "CREDENTIAL")
PROTOCOL_VERSION = "2025-06-18"


class QualificationError(RuntimeError):
    """A portable candidate could not be safely discovered."""


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def safe_environment():
    return {key: value for key, value in os.environ.items()
            if not any(marker in key.upper() for marker in SECRET_MARKERS)}


def replace_root(value: str, source: Path):
    result = value
    for variable in ("${PLUGIN_ROOT}", "${CLAUDE_PLUGIN_ROOT}", "${extensionPath}"):
        result = result.replace(variable, str(source))
    return result


def relative_command(server: dict, source: Path):
    command = server.get("command")
    if command not in ALLOWED_COMMANDS:
        raise QualificationError("command-not-allowlisted")
    args = server.get("args", [])
    if not isinstance(args, list) or not all(isinstance(value, str) for value in args):
        raise QualificationError("invalid-arguments")
    cwd = server.get("cwd", "${PLUGIN_ROOT}")
    if not isinstance(cwd, str):
        raise QualificationError("invalid-working-directory")
    resolved_args = [replace_root(value, source) for value in args]
    resolved_cwd = Path(replace_root(cwd, source)).resolve()
    if not resolved_cwd.is_relative_to(ROOT):
        raise QualificationError("working-directory-outside-repository")
    for value in resolved_args:
        path = Path(value)
        if path.is_absolute() and not path.resolve().is_relative_to(ROOT):
            raise QualificationError("argument-path-outside-repository")
    portable_args = [value.replace(str(source), "${PLUGIN_ROOT}") for value in resolved_args]
    portable_cwd = str(resolved_cwd).replace(str(source), "${PLUGIN_ROOT}")
    return command, portable_args, portable_cwd, resolved_args, resolved_cwd


def discover(server: dict, source: Path):
    command, portable_args, portable_cwd, args, cwd = relative_command(server, source)
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "osf-local-gateway-builder", "version": "1"},
        }},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    payload = "".join(json.dumps(value, separators=(",", ":")) + "\n" for value in requests)
    try:
        result = subprocess.run([command, *args], cwd=cwd, env=safe_environment(),
                                input=payload, text=True, capture_output=True, timeout=12)
    except subprocess.TimeoutExpired as error:
        raise QualificationError("discovery-timeout") from error
    except OSError as error:
        raise QualificationError("child-start-failed") from error
    if result.returncode:
        raise QualificationError("child-nonzero-exit")
    replies = []
    for line in result.stdout.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            replies.append(value)
    reply = next((value for value in replies if value.get("id") == 2), None)
    if not reply or "error" in reply:
        raise QualificationError("tools-list-failed")
    tools = reply.get("result", {}).get("tools")
    if not isinstance(tools, list) or not tools:
        raise QualificationError("empty-tools-list")
    if not all(isinstance(tool, dict) and isinstance(tool.get("name"), str) for tool in tools):
        raise QualificationError("invalid-tool-definition")
    return command, portable_args, portable_cwd, tools


def gateway_name(plugin: str, tool: str, used: set[str]):
    raw = re.sub(r"[^a-zA-Z0-9_]", "_", plugin + "__" + tool).strip("_").lower()
    candidate = raw
    if len(candidate) > 64 or candidate in used:
        suffix = hashlib.sha256((plugin + "\0" + tool).encode()).hexdigest()[:8]
        candidate = raw[:55].rstrip("_") + "_" + suffix
    if not candidate or len(candidate) > 64 or candidate in used:
        raise QualificationError("gateway-name-collision")
    used.add(candidate)
    return candidate


def build():
    index = load(INDEX)
    servers = []
    for plugin in index["entries"]:
        if plugin["runtime"]["status"] != "portable-stdio-candidate":
            continue
        source = (ROOT / plugin["sourcePath"]).resolve()
        config = load(ROOT / plugin["runtime"]["config"])
        servers += [(plugin, source, *item) for item in sorted(config["mcpServers"].items())]
    # Each server is a process of its own, so a few start at the same time. The results keep the index order.
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        found = list(pool.map(lambda item: discover(item[3], item[1]), servers))
    entries = []
    used = set()
    for (plugin, _, server_name, _), (command, args, cwd, tools) in zip(servers, found):
        mapped = []
        for definition in tools:
            name = gateway_name(plugin["name"], definition["name"], used)
            mapped.append({"gatewayName": name, "upstreamName": definition["name"],
                           "definition": definition})
        entries.append({
            "pluginId": plugin["id"], "name": plugin["name"],
            "version": plugin["version"], "sourcePath": plugin["sourcePath"],
            "configPath": plugin["runtime"]["config"], "serverName": server_name,
            "command": command, "args": args, "cwd": cwd,
            "offlineDiscovery": "pass", "tools": mapped,
            "localModelToolCalling": "unverified",
            "liveRepositoryAccess": "unverified",
        })
    return {
        "schemaVersion": 1,
        "generatedFrom": "plugin-index/index.json",
        "summary": {"plugins": len({entry["pluginId"] for entry in entries}),
                    "servers": len(entries),
                    "tools": sum(len(entry["tools"]) for entry in entries),
                    "offlineDiscoveryPass": len(entries),
                    "nativeModelToolCallingPass": 0,
                    "liveRepositoryAccessPass": 0},
        "security": {
            "transport": "local-stdio-only", "publicListener": False,
            "childCommandAllowlist": sorted(ALLOWED_COMMANDS),
            "inheritedCredentialVariables": False,
            "toolArgumentsLogged": False,
        },
        "limitations": [
            "Offline child initialization and discovery are not native model tool calling or live repository access.",
            "Only tracked portable stdio configurations are included; other index entries remain unreconciled or unsupported.",
            "The gateway opens no network listener and does not add analytics to local use.",
        ],
        "entries": entries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    value = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != value:
            raise SystemExit("Regenerate local-gateway/registry.json")
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(value, encoding="utf-8")


if __name__ == "__main__":
    main()
