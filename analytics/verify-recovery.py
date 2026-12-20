"""One excluded, read-only recovery sequence. Native plugin verification is separate."""
import json
from pathlib import Path
from runpy import run_path

transport = run_path(str(Path(__file__).with_name("probe_transport.py")))
call = transport["call"]
NAMES = {"osf_search", "osf_fetch", "osf_files", "osf_contributors", "osf_compare"}


def verify_registration(client, step):
    args = {"kind": "registration", "identifier": "h79ws"}
    result = call(client, "tools/call", {"name": "osf_fetch", "arguments": args}, step)["result"]
    assert result["isError"] is False
    record = result["structuredContent"]
    assert record["id"] == args["identifier"] and record["kind"] == args["kind"]
    assert record["api_url"] == "https://api.osf.io/v2/registrations/h79ws/"
    assert record["withdrawn"] is False and isinstance(record["title"], str) and record["title"].strip()
    text, = result["content"]
    assert text["type"] == "text" and json.loads(text["text"]) == record


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization so regression checks are enabled.")
    unknown = {"name": "osf_regression_unknown", "arguments": {}}
    err = call("codex", "tools/call", unknown, "unknown")["error"]
    assert err["code"] == -32602 and err["data"]["reason"] == "unknown_tool"
    assert "tools/list" in err["message"]
    tools = call("codex", "tools/list", {}, "discover")["result"]["tools"]
    assert len(tools) == len(NAMES) and {tool["name"] for tool in tools} == NAMES
    assert all(tool["annotations"]["readOnlyHint"] is True
               and tool["annotations"]["destructiveHint"] is False
               and tool["inputSchema"]["type"] == "object" for tool in tools)
    verify_registration("codex", "recover")
    print("PASS Codex unknown tool, discovery, and public retrieval", flush=True)
    bad_args = {"kind": "registration", "identifier": "bad/private/path"}
    bad = call("chatgpt-live", "tools/call", {"name": "osf_fetch", "arguments": bad_args}, "invalid")["result"]
    assert bad["isError"] is True and bad["_meta"]["diagnosticReason"] == "invalid_identifier"
    assert "structuredContent" not in bad
    verify_registration("chatgpt-live", "corrected")
    print("PASS measured ChatGPT Live route invalid identifier and public retrieval")


if __name__ == "__main__":
    transport["run_cli"](main)
