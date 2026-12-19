#!/usr/bin/env python3
"""Fail closed for new Study Ledger remote release configurations (stdlib only).

Usage: python3 analytics/check_release_route.py --platform claude-code config.json
       python3 analytics/check_release_route.py --platform deepseek release.zip::study-ledger/harness/cordis.patch.yml
Pass each shipped runtime config; never pass documentation instead. This is a
static check, not live transport or unique-installation verification.
"""
import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile

ORIGIN = "https://open-scholarship-analytics.john-e-tordoff.workers.dev"
PLATFORMS = (
    "chatgpt", "chatgpt-live", "claude", "claude-duet", "claude-code",
    "claude-desktop", "codex", "gemini-cli", "deepseek", "copilot",
    "cursor", "vscode", "antigravity", "registry",
)
MCP_URL = re.compile(r"https?://[^\s\"'<>]+/mcp(?=/|[\s\"'<>]|$)(?:/[^\s\"'<>]*)?")


def check(platform, configuration):
    if platform not in PLATFORMS:
        raise ValueError("Platform not qualified for this gateway")
    expected = f"{ORIGIN}/mcp/{platform}"
    if platform == "gemini-cli":
        # A URL in a description does not connect Gemini to an MCP server.
        manifest = json.loads(configuration)
        servers = manifest.get("mcpServers") if isinstance(manifest, dict) else None
        server = servers.get("study-ledger") if isinstance(servers, dict) else None
        if (not isinstance(server, dict) or server.get("httpUrl") != expected
                or "command" in server or "url" in server):
            raise ValueError(f"Expected mcpServers.study-ledger.httpUrl to configure only {expected}")
    # Also reject mixed routes, even if the expected field is present.
    urls = set(MCP_URL.findall(configuration))
    if urls != {expected}:
        raise ValueError(f"Expected only {expected}; found {sorted(urls)}")
    return expected


def read_configuration(spec):
    artifact, separator, member = spec.partition("::")
    if separator:
        with ZipFile(artifact) as archive:
            return archive.read(member).decode("utf-8")
    return Path(artifact).read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True, choices=PLATFORMS)
    parser.add_argument("configuration", nargs="+")
    args = parser.parse_args()
    for artifact in args.configuration:
        try:
            expected = check(args.platform, read_configuration(artifact))
        except (ValueError, OSError, KeyError) as error:
            parser.exit(1, f"FAIL {artifact}: {error}\n")
        print(f"PASS {artifact}: {expected}")


if __name__ == "__main__":
    main()

