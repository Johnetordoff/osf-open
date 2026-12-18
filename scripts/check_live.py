"""Opt-in public OSF smoke test. Requires the official Python MCP SDK (mcp 1.x).

Run python3 scripts/check_live.py [dist/osf-open.zip] from a trusted checkout.
Use the portable ZIP, Claude plugin ZIP or desktop MCPB. Only the test client uses the SDK.
"""

import argparse
import asyncio
from datetime import timedelta
import json
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def smoke(root):
    if (root / "manifest.json").exists():
        config = json.loads((root / "manifest.json").read_text())["server"]["mcp_config"]
        placeholder = "${__dirname}"
    else:
        claude = (root / ".mcp.json").is_file()
        filename = ".mcp.json" if claude else "mcp.json"
        config = json.loads((root / filename).read_text())["mcpServers"]["osf-open"]
        placeholder = "${CLAUDE_PLUGIN_ROOT}" if claude else "${PLUGIN_ROOT}"
    # The SDK strips most environment variables. Pass through the proxy and trust
    # configuration for the public HTTPS calls, never API keys or OSF credentials.
    network = {"HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR"}
    network.add("NODE_EXTRA_CA_CERTS")
    env = {k: v for k, v in os.environ.items() if k.upper() in network}
    if config["command"] == "node":
        env.update(NODE_USE_ENV_PROXY="1", NODE_USE_SYSTEM_CA="1")
    server = StdioServerParameters(
        command=config["command"],
        args=[arg.replace(placeholder, str(root)) for arg in config["args"]],
        cwd=config.get("cwd", str(root)).replace(placeholder, str(root)),
        env=env,
    )

    async with stdio_client(server) as (reader, writer), ClientSession(reader, writer) as session:
        info = await session.initialize()
        tools = (await session.list_tools()).tools
        print(info.serverInfo.name, info.serverInfo.version, info.protocolVersion, flush=True)
        assert {t.name for t in tools} == {"osf_search", "osf_fetch", "osf_files", "osf_contributors"}
        assert all(t.annotations and t.annotations.readOnlyHint for t in tools)

        async def call(name, **args):
            result = await session.call_tool(name, args, read_timeout_seconds=timedelta(seconds=30))
            if result.isError:
                raise RuntimeError(f"{name} failed: {result.content[0].text}")
            data = result.structuredContent
            assert data and json.loads(result.content[0].text) == data
            print(name, data.get("api_url", f"page {data.get('page')}"), flush=True)
            return data

        query = {"kind": "registration", "query": "coastal", "limit": 2}
        first = await call("osf_search", **query)
        assert first["next_page"] == 2 and first["results"]
        second = await call("osf_search", **query, page=first["next_page"])
        assert second["page"] == 2 and second["results"]
        study = first["results"][0]
        record = await call("osf_fetch", kind=study["kind"], identifier=study["url"])
        assert record["id"] == study["id"]

        ref = {"kind": "project", "identifier": "https://osf.io/ywsdm/"}
        people = await call("osf_contributors", **ref)
        assert any(person["name"] for person in people["results"])
        files = await call("osf_files", **ref)
        folder = next(row for row in files["results"] if row["kind"] == "folder" and row["name"] == "code")
        children = await call("osf_files", **ref, folder_id=folder["id"])
        assert any(item["kind"] == "file" and item["url"] for item in children["results"])
        print("Verified four read-only tools, pagination and nested OSF Storage metadata.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, nargs="?", help="Trusted portable ZIP, Claude ZIP or MCPB")
    args = parser.parse_args()
    if args.package:
        with tempfile.TemporaryDirectory() as tmp, ZipFile(args.package) as bundle:
            bundle.extractall(tmp)
            asyncio.run(smoke(Path(tmp)))
    else:
        asyncio.run(smoke(Path(__file__).resolve().parents[1]))
