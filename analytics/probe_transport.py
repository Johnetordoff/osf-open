"""One request per fixture. Only a fixed category or HTTP status can escape on failure."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from runpy import run_path
import subprocess

cooldown = run_path(str(Path(__file__).with_name("cooldown.py")))


class ProbeFailure(RuntimeError):
    """Construct with fixed labels and sanitized deadlines only."""


def rejected(label, value):
    deadline = cooldown["utc_deadline"](value)
    return ProbeFailure(label + (" retry_not_before=" + deadline if deadline else ""))


def run_cli(main):
    parser = argparse.ArgumentParser()
    parser.add_argument("--not-before", type=cooldown["parse_utc"])
    options = parser.parse_args()
    if options.not_before and options.not_before > datetime.now(timezone.utc):
        raise SystemExit("probe skipped_cooldown")
    try:
        main()
    except ProbeFailure as exc:
        raise SystemExit(str(exc)) from None
    except Exception:
        raise SystemExit("probe content or protocol failed") from None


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
            "--data-binary", "@-", "--write-out", "\n%{http_code}\t%header{retry-after}", BASE + client,
        ], input=json.dumps(payload).encode(), capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise ProbeFailure("probe transport failed") from None
    body, sep, status = result.stdout.rpartition(b"\n")
    status, _, retry = status.partition(b"\t")
    if sep and len(status) == 3 and status.isdigit() and 300 <= int(status) <= 599:
        if status in (b"429", b"503"):
            raise rejected(f"probe HTTP {int(status)}", retry.decode("ascii", errors="replace"))
        raise ProbeFailure(f"probe HTTP {int(status)}")
    if result.returncode or status == b"000":
        raise ProbeFailure("probe transport failed")
    try:
        reply = json.loads(body)
    except (ValueError, RecursionError):
        raise ProbeFailure("probe protocol failed") from None
    if (status != b"200" or not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0"
            or reply.get("id") != ident or ("result" in reply) == ("error" in reply)
            or not isinstance(reply.get("result", reply.get("error")), dict)):
        raise ProbeFailure("probe protocol failed")
    meta = reply.get("result", {}).get("_meta", {})
    if not isinstance(meta, dict):
        raise ProbeFailure("probe protocol failed")
    if meta.get("rateLimited") is True or meta.get("diagnosticReason") == "tool_rate_limit":
        raise rejected("probe HTTP 200 tool throttle", meta.get("retryAfterSeconds"))
    return reply
