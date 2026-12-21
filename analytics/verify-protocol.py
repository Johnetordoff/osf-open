"""Verify public MCP discovery on both deployed hosts, without any provider lookup."""
import argparse
import json
import urllib.error
import urllib.request

ENDPOINTS = {
    "gateway": "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/registry",
    "pages": "https://study-ledger-research.pages.dev/mcp/registry",
}
NAMES = {"osf_search", "osf_fetch", "osf_files", "osf_contributors", "osf_compare"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = urllib.request.build_opener(NoRedirect)


def send(endpoint, method=None, params=None, modern=False):
    headers = {"User-Agent": "OSF-regression-healthcheck/1.0",
               "Accept": "application/json, text/event-stream"}
    body = None
    if method is not None:
        headers["Content-Type"] = "application/json"
        headers["MCP-Protocol-Version"] = "2026-07-28" if modern else "2025-11-25"
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
        body = json.dumps(payload).encode()
    req = urllib.request.Request(endpoint, data=body, headers=headers)
    try:
        response = opener.open(req, timeout=20)
    except urllib.error.HTTPError as e:
        response = e
    with response:
        status = response.status
        raw = response.read(1048577)
        if len(raw) > 1048576:
            raise RuntimeError("oversized response")
        result = json.loads(raw)
        if method is not None and status == 200:
            assert result["jsonrpc"] == "2.0" and result["id"] == 1
        return status, result, response.headers.get("Allow")


def check(endpoint, full):
    status, listing, _ = send(endpoint, "tools/list")
    assert status == 200 and {t["name"] for t in listing["result"]["tools"]} == NAMES
    # Default recurring check: no invalid request, quota claim, or provider fetch.
    for method, key in (("resources/list", "resources"),
                        ("resources/templates/list", "resourceTemplates"),
                        ("prompts/list", "prompts")):
        status, reply, _ = send(endpoint, method)
        assert status == 200 and reply["result"] == {key: []}
        if full:
            status, reply, _ = send(endpoint, method, modern=True)
            assert status == 200 and reply["result"] == {key: [], "resultType": "complete"}
    if full:
        for method, params in (
            ("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                            "clientInfo": {"name": "osf-regression-healthcheck", "version": "1"}}),
            ("server/discover", {}),
        ):
            status, reply, _ = send(endpoint, method, params, method == "server/discover")
            caps = reply["result"]["capabilities"]
            assert status == 200 and "tools" in caps
            assert caps["resources"] == caps["prompts"] == {"listChanged": False}
        status, reply, allow = send(endpoint)
        assert status == 405 and allow == "POST" and "POST JSON-RPC" in reply["error"]
        # One harmless excluded negative fixture, not a recurring error producer.
        status, reply, _ = send(endpoint, "tools/call", {"name": "search", "arguments": {}})
        assert status == 200 and reply["error"]["code"] == -32602
        assert reply["error"]["data"]["reason"] == "unknown_tool"
        assert set(reply["error"]["data"]["availableTools"]) == NAMES


def main():
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deployment-check", action="store_true",
                        help="Also verify modern and negative transport controls once")
    options = parser.parse_args()
    for label, endpoint in ENDPOINTS.items():
        try:
            check(endpoint, options.deployment_check)
        except Exception:
            # Do not print raw remote responses, identifiers or request metadata.
            raise SystemExit(f"FAIL {label}: protocol compatibility not verified") from None
        print(f"PASS {label}: empty inventories and five read-only tools", flush=True)
    print("No provider requests; known healthcheck traffic excluded from adoption.", flush=True)


if __name__ == "__main__":
    main()
