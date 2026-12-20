#!/usr/bin/env python3
"""Check staged local Finder MCP initialization, discovery and Antigravity tool names.

No provider requests or model calls. Run only on trusted, explicitly selected
staged development packages. A passing result is not a directory release gate.
"""
import argparse
import json
import subprocess
from pathlib import Path

def check(root):
    root = root.resolve()
    cfg = json.loads((root / "mcp_config.json").read_text(encoding="utf-8"))
    meta = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    server = cfg["mcpServers"]["r"]
    if set(server) != {"command","args","cwd"} or server["command"] not in {"node","python3"} or server["cwd"] != "${PLUGIN_ROOT}":
        raise ValueError("Unexpected staged local configuration")
    args = []
    for arg in server["args"]:
        if arg.startswith("${PLUGIN_ROOT}/"):
            path = (root / arg[len("${PLUGIN_ROOT}/"):]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("Runtime path outside package or missing")
            args.append(str(path))
        else:
            args.append(arg)
    messages = [
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-11-25","capabilities":{},
            "clientInfo":{"name":"osf-package-qa","version":"1"}}},
        {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
    ]
    r=subprocess.run([server["command"],*args],cwd=root,
        input="".join(json.dumps(m)+"\n" for m in messages),
        capture_output=True,text=True,timeout=20,check=True)
    init, discovery = [json.loads(line) for line in r.stdout.splitlines()]
    if init.get("id")!=1 or discovery.get("id")!=2 or "tools" not in init["result"]["capabilities"]:
        raise ValueError("MCP initialization/discovery mismatch")
    tools = discovery["result"]["tools"]
    if not tools or not all(t["annotations"]["readOnlyHint"] is True and t["annotations"]["destructiveHint"] is False for t in tools):
        raise ValueError("Unexpected tool permissions")
    prefix = "mcp_" + meta["name"] + "_r_"
    maximum = max(len(prefix+t["name"]) for t in tools)
    return {"name":meta["name"],"tools":len(tools),"max_qualified_tool_length":maximum,
            "status":"namespace-hold" if maximum > 64 else "pass"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packages",type=Path,nargs="+")
    a=p.parse_args()
    results=[]
    for root in a.packages:
        try:
            result=check(root)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            result={"name":root.name,"status":"unverified","reason":type(exc).__name__}
        results.append(result)
    print(json.dumps(results,indent=2))
    return 0 if all(r["status"]=="pass" for r in results) else 1

if __name__=="__main__":
    raise SystemExit(main())
