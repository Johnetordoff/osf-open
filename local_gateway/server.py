#!/usr/bin/env python3
"""Serve the generated Open Scholarship registry over local MCP stdio.

No socket is opened.  A selected tool call starts exactly one allowlisted child
process, forwards one MCP call, returns the result and closes the child.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "local-gateway" / "registry.json"
PRODUCT_TITLES = json.loads((ROOT / "plugin-index" / "titles.json").read_text(encoding="utf-8"))
TOOL_LABELS = {"search": "Search", "record": "Read Record", "fetch": "Read Record",
               "files": "List Files", "contributors": "List Contributors"}
SECRET_MARKERS = ("TOKEN", "SECRET", "PASSWORD", "API_KEY", "AUTH", "COOKIE", "CREDENTIAL")
PROTOCOL_VERSION = "2025-06-18"
MAX_INPUT_BYTES = 1_000_000
MAX_OUTPUT_BYTES = 8_000_000


def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def tool_map(value):
    result = {}
    for entry in value["entries"]:
        for tool in entry["tools"]:
            result[tool["gatewayName"]] = (entry, tool)
    return result


def public_definition(entry, tool):
    value = dict(tool["definition"])
    value["name"] = tool["gatewayName"]
    description = value.get("description", "")
    product = PRODUCT_TITLES[entry["name"]]
    value["description"] = f"[{product}] {description}".rstrip()
    if not value.get("title"):
        action = TOOL_LABELS.get(tool["upstreamName"].rsplit("_", 1)[-1])
        value["title"] = f"{product} · {action}" if action else product
    return value


def safe_environment():
    return {key: value for key, value in os.environ.items()
            if not any(marker in key.upper() for marker in SECRET_MARKERS)}


def resolve(entry, value):
    source = (ROOT / entry["sourcePath"]).resolve()
    resolved = value.replace("${PLUGIN_ROOT}", str(source))
    path = Path(resolved)
    if path.is_absolute() and not path.resolve().is_relative_to(ROOT):
        raise ValueError("path-outside-repository")
    return resolved


def call_child(entry, tool, arguments):
    if entry["command"] != "python3":
        raise RuntimeError("command-not-allowlisted")
    command = [entry["command"], *[resolve(entry, arg) for arg in entry["args"]]]
    cwd = Path(resolve(entry, entry["cwd"])).resolve()
    if not cwd.is_relative_to(ROOT):
        raise RuntimeError("working-directory-outside-repository")
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "osf-local-gateway", "version": "1"},
        }},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
            "name": tool["upstreamName"], "arguments": arguments,
        }},
    ]
    payload = "".join(json.dumps(value, separators=(",", ":")) + "\n" for value in requests)
    try:
        result = subprocess.run(command, cwd=cwd, env=safe_environment(), input=payload,
                                text=True, capture_output=True, timeout=45)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("child-timeout") from error
    except OSError as error:
        raise RuntimeError("child-start-failed") from error
    if result.returncode:
        raise RuntimeError("child-nonzero-exit")
    if len(result.stdout.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise RuntimeError("child-output-limit")
    for line in result.stdout.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and value.get("id") == 2:
            if "error" in value:
                raise RuntimeError("upstream-jsonrpc-error")
            if "result" not in value:
                raise RuntimeError("missing-upstream-result")
            return value["result"]
    raise RuntimeError("missing-upstream-response")


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id,
            "error": {"code": code, "message": message}}


def handle(request, value, tools):
    request_id = request.get("id")
    method = request.get("method")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {
            "protocolVersion": request.get("params", {}).get("protocolVersion", PROTOCOL_VERSION),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "open-scholarship-local-gateway",
                           "title": "Open Scholarship Local Gateway", "version": "1"},
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        definitions = [public_definition(entry, tool)
                       for entry in value["entries"] for tool in entry["tools"]]
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": definitions}}
    if method == "tools/call":
        params = request.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return error(request_id, -32602, "Invalid tool call")
        selected = tools.get(params["name"])
        if selected is None:
            return error(request_id, -32601, "Unknown local gateway tool")
        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            return error(request_id, -32602, "Invalid tool arguments")
        try:
            result = call_child(*selected, arguments)
        except (RuntimeError, ValueError):
            return error(request_id, -32000, "Local child tool failed")
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    if request_id is None:
        return None
    return error(request_id, -32601, "Method not found")


def main():
    value = registry()
    tools = tool_map(value)
    for raw in sys.stdin.buffer:
        if len(raw) > MAX_INPUT_BYTES:
            reply = error(None, -32600, "Request too large")
        else:
            try:
                request = json.loads(raw)
                if not isinstance(request, dict):
                    raise ValueError
                reply = handle(request, value, tools)
            except (json.JSONDecodeError, ValueError):
                reply = error(None, -32700, "Parse error")
        if reply is not None:
            print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
