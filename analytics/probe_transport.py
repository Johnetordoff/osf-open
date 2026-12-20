"""One request per fixture. Only a fixed category or HTTP status can escape on failure."""
import json
import subprocess

BASE = "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/"


def call(client, method, params, ident):
    if client not in ("codex", "chatgpt-live", "registry"):
        raise ValueError("Unknown probe route")
    payload = {"jsonrpc": "2.0", "id": ident, "method": method, "params": params}
    # Keep the body out of process arguments and exception messages. -q must
    # come first to prevent local curl defaults from redirecting or retrying.
    try:
        result = subprocess.run([
            "curl", "-q", "-sS", "--max-time", "25", "--max-filesize", "1048576",
            "-A", "OSF-regression-healthcheck/1.0", "-H", "Content-Type: application/json",
            "-H", "Accept: application/json, text/event-stream",
            "-H", "MCP-Protocol-Version: 2025-11-25",
            "--data-binary", "@-", "--write-out", "\n%{http_code}", BASE + client,
        ], input=json.dumps(payload).encode(), capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("probe transport failed") from None
    body, sep, status = result.stdout.rpartition(b"\n")
    if sep and len(status) == 3 and status.isdigit() and 300 <= int(status) <= 599:
        raise RuntimeError(f"probe HTTP {int(status)}")
    if result.returncode or status == b"000":
        raise RuntimeError("probe transport failed")
    try:
        reply = json.loads(body)
    except (ValueError, RecursionError):
        raise RuntimeError("probe protocol failed") from None
    if (status != b"200" or not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0"
            or reply.get("id") != ident or ("result" in reply) == ("error" in reply)
            or not isinstance(reply.get("result", reply.get("error")), dict)):
        raise RuntimeError("probe protocol failed")
    return reply
