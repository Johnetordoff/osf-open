#!/usr/bin/env python3
"""Fail closed for new Study Ledger remote release configurations (stdlib only).

Usage: python3 analytics/check_release_route.py --platform claude-code config.json
       python3 analytics/check_release_route.py --platform claude-code --finder finder-for-arxiv plugins/claude/finder-for-arxiv/.mcp.json
       python3 analytics/check_release_route.py --platform deepseek release.zip::study-ledger/harness/cordis.patch.yml
Pass each shipped runtime config; never pass documentation instead. This is a
static check, not live transport or unique-installation verification.
"""
import argparse
import json
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ORIGIN = "https://open-scholarship-analytics.john-e-tordoff.workers.dev"
PLATFORMS = (
    "chatgpt", "chatgpt-live", "claude", "claude-duet", "claude-code",
    "claude-desktop", "codex", "gemini-cli", "deepseek", "copilot",
    "cursor", "vscode", "antigravity", "registry",
)
MCP_URL = re.compile(r"https?://[^\s\"'<>]+/mcp(?=/|[\s\"'<>]|$)(?:/[^\s\"'<>]*)?")

# Actual packaged JSON paths. The DeepSeek rebuild also emits JSON for its .yml patch.
ROUTES = {
    "codex": (("mcpServers", "osf-open"), "url", {"type": "streamable-http"}),
    "chatgpt": (("mcpServers", "study-ledger"), "url", {"type": "streamable-http"}),
    "claude": (("mcpServers", "study-ledger"), "url", {"type": "http"}),
    "claude-code": (("mcpServers", "study-ledger"), "url", {"type": "http"}),
    "antigravity": (("mcpServers", "study-ledger"), "serverUrl", {}),
    "gemini-cli": (("mcpServers", "study-ledger"), "httpUrl", {}),
    "registry": (("remotes", 0), "url", {"type": "streamable-http"}),
    "deepseek": ((0, "insert", 0, "config"), "url",
                 {"serverName": "study-ledger", "transport": "streamable-http"}),
}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field in release configuration")
        result[key] = value
    return result


def check_server(platform, server, expected):
    if platform not in ROUTES:
        # URL-only integrations have no packaged client schema yet. Never
        # qualify a manifest by finding the endpoint in arbitrary text.
        if server != {"url": expected}:
            raise ValueError(f"Expected a single {platform} URL setting")
        return
    path, field, required = ROUTES[platform]
    try:
        for key in path:
            server = server[key]
    except (KeyError, IndexError, TypeError):
        raise ValueError(f"Missing {platform} server configuration") from None
    other_fields = {"url","httpUrl","serverUrl"} - {field}
    if (not isinstance(server, dict) or server.get(field) != expected
            or "command" in server or any(f in server for f in other_fields)
            or any(server.get(k) != v for k, v in required.items())):
        raise ValueError(f"Expected the {platform} server to configure only {expected}")


def check(platform, configuration):
    if platform not in PLATFORMS:
        raise ValueError("Platform not qualified for this gateway")
    expected = f"{ORIGIN}/mcp/{platform}"
    settings = json.loads(configuration, object_pairs_hook=unique_fields)
    check_server(platform, settings, expected)
    # Normalize JSON escapes so all embedded endpoints are checked.
    configuration = json.dumps(settings, ensure_ascii=False)
    # Also reject mixed routes, even if the expected field is present.
    urls = set(MCP_URL.findall(configuration))
    if urls != {expected}:
        raise ValueError(f"Unexpected or missing MCP route for {platform}. Expected only {expected}")
    return expected


FINDER_NAME = re.compile(r"[a-z0-9-]{1,80}")


def check_finder(platform, name, configuration):
    """A hosted Finder's Claude config names exactly one HTTP server on its own route."""
    if platform not in PLATFORMS:
        raise ValueError("Platform not qualified for this gateway")
    if not FINDER_NAME.fullmatch(name):
        raise ValueError("Invalid Finder plugin name")
    expected = f"{ORIGIN}/finder/{name}/mcp/{platform}"
    settings = json.loads(configuration, object_pairs_hook=unique_fields)
    servers = settings.get("mcpServers") if isinstance(settings, dict) else None
    if (not isinstance(servers, dict) or list(settings) != ["mcpServers"] or len(servers) != 1
            or list(servers.values())[0] != {"type": "http", "url": expected}):
        raise ValueError(f"Expected one {platform} Finder server configuring only {expected}")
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
    parser.add_argument("--finder", metavar="PLUGIN", help="Check a hosted Finder route for this plugin name.")
    parser.add_argument("configuration", nargs="+")
    args = parser.parse_args()
    for artifact in args.configuration:
        try:
            text = read_configuration(artifact)
            expected = (check_finder(args.platform, args.finder, text) if args.finder
                        else check(args.platform, text))
        except (ValueError, OSError, KeyError, BadZipFile) as error:
            parser.exit(1, f"FAIL {artifact}: {error}\n")
        print(f"PASS {artifact}: {expected}")


if __name__ == "__main__":
    main()

