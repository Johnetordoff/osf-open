"""Print a local Study Ledger configuration snippet without changing any settings."""
import argparse
import json
from pathlib import Path
import sys

CLIENTS = ("antigravity", "claude-desktop", "codex", "copilot", "cursor", "deepseek", "vscode")
ROOT = Path(__file__).resolve().parents[1]


def render(client):
    command = sys.executable
    args = [str(ROOT / "server.py")]
    launch = {"command": command, "args": args}
    if client == "deepseek":
        # A YAML list entry, using flow syntax for safe path quoting.
        entry = {"id": "mcp-osf-open", "name": "@deepseek-ai/dsh-mcp-client",
                 "config": {"serverName": "osf-open", "transport": "stdio", **launch}}
        return "- " + json.dumps(entry, ensure_ascii=False)
    if client == "codex":
        return ("[mcp_servers.osf-open]\n"
                f"command = {json.dumps(command, ensure_ascii=False)}\n"
                f"args = {json.dumps(args, ensure_ascii=False)}")
    if client in ("copilot", "vscode"):
        tools = json.loads((ROOT / "tools.json").read_text(encoding="utf-8"))
        launch.update(type="local", tools=[tool["name"] for tool in tools])
    elif client == "cursor":
        launch["type"] = "stdio"
    return json.dumps({"mcpServers": {"osf-open": launch}}, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=CLIENTS)
    parser.add_argument("--measured-url", action="store_true", help="Print the platform-specific remote MCP URL only; keeps local configuration unchanged")
    args = parser.parse_args()
    print("https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/" + args.client if args.measured_url else render(args.client))
