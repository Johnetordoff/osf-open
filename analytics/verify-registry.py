"""Read-only synthetic Registry gate. Eight tool attempts, all excluded from adoption."""
import json
import subprocess

BASE = "https://open-scholarship-analytics.john-e-tordoff.workers.dev"
NAMES = {"osf_search", "osf_fetch", "osf_files", "osf_contributors", "osf_compare"}


def request(method, params, rpc_id):
    msg = {"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params}
    result = subprocess.run([
        "curl", "-q", "-fsS", "--max-time", "25", "-A", "OSF-regression-healthcheck/1.0",
        "-H", "Content-Type: application/json", "-H", "Accept: application/json, text/event-stream",
        "-H", "MCP-Protocol-Version: 2025-11-25", "--data-binary", json.dumps(msg),
        BASE + "/mcp/registry",
    ], check=True, capture_output=True, text=True)
    obj = json.loads(result.stdout)
    assert obj["jsonrpc"] == "2.0" and obj["id"] == rpc_id, rpc_id
    assert ("error" in obj) != ("result" in obj), rpc_id
    return obj


def lookup(name, args):
    body = request("tools/call", {"name": name, "arguments": args}, name)
    assert "error" not in body and body["result"]["isError"] is False, name
    result = body["result"]
    data = result["structuredContent"]
    assert isinstance(data, dict) and result["content"][0]["type"] == "text", name
    assert json.loads(result["content"][0]["text"]) == data, name
    return data


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization so regression checks are enabled.")
    init = {"protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "osf-regression-healthcheck", "version": "1"}}
    assert request("initialize", init, "init")["result"]["protocolVersion"] == init["protocolVersion"]
    tools = request("tools/list", {}, "list")["result"]["tools"]
    assert len(tools) == len(NAMES) and {t["name"] for t in tools} == NAMES
    assert all(t["annotations"]["readOnlyHint"] is True and
               t["annotations"]["destructiveHint"] is False for t in tools)
    schema = next(t["inputSchema"] for t in tools if t["name"] == "osf_search")
    assert set(schema["required"]) == {"kind", "query"} and schema["properties"]["limit"]["type"] == "integer"
    print("PASS initialize and discover five read-only tools", flush=True)

    for message, reason in [
        ({"query": "coastal"}, "missing_kind"),
        ({"kind": "nodes", "query": "coastal"}, "invalid_kind"),
        ({"kind": "registration", "query": "coastal", "limit": "1"}, "invalid_limit"),
    ]:
        body = request("tools/call", {"name": "osf_search", "arguments": message}, reason)
        assert body["error"]["code"] == -32602 and body["error"]["data"]["reason"] == reason, reason
        print("PASS rejected invalid input", reason, flush=True)

    search = lookup("osf_search", {"kind": "project", "query": "reproducibility", "limit": 1})
    assert len(search["results"]) == 1
    hit = search["results"][0]
    assert hit["kind"] == "project" and "reproducibility" in hit["title"].lower()
    assert hit["api_url"] == f"https://api.osf.io/v2/nodes/{hit['id']}/"
    assert hit["lookup"] == {"kind": hit["kind"], "identifier": hit["id"]}
    record = lookup("osf_fetch", {"kind": hit["kind"], "identifier": hit["api_url"]})
    assert record["id"] == hit["id"] and record["kind"] == hit["kind"]
    print("PASS search and fetch using the returned public API link", flush=True)

    # Directory and contributor checks use a known populated project. Search rankings vary.
    project = {"kind": "project", "identifier": "4827u", "limit": 2}
    for name in ("osf_files", "osf_contributors"):
        page = lookup(name, project)
        assert page["id"] == project["identifier"] and page["kind"] == project["kind"], name
        assert 0 < len(page["results"]) <= project["limit"] and all(row["name"] for row in page["results"]), name
        print("PASS", name, flush=True)

    pair = lookup("osf_compare", {"registration": "10.17605/OSF.IO/H79WS", "preprint": "kqxy8_v1"})
    assert pair["registration"]["id"] == "h79ws" and pair["preprint"]["id"] == "kqxy8_v1"
    assert pair["link_status"] == "explicit" and pair["publication_minus_registration_days"] == 18
    print("PASS explicit registration DOI and versioned preprint comparison", flush=True)


if __name__ == "__main__":
    main()
