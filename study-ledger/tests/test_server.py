"""Exercise both MCP transports with local fixtures. No internet access needed."""
from http.client import HTTPConnection
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

import server


def request(method, **params):
    return json.dumps({"jsonrpc": "2.0", "id": 7, "method": method, "params": params}).encode()


class ServerTests(unittest.TestCase):
    def test_handshake_and_tool_discovery_over_stdio(self):
        frames = [request("initialize", protocolVersion="2025-06-18"),
                  b'{"jsonrpc":"2.0","method":"notifications/initialized"}',
                  request("server/discover"), request("tools/list"), request("ping")]
        root = Path(server.__file__).parent
        cmd = json.loads((root / "mcp.json").read_text())["mcpServers"]["osf-open"]
        script = cmd["args"][0].replace("${PLUGIN_ROOT}", str(root))
        result = subprocess.run([sys.executable, script], input=b"\n".join(frames) + b"\n",
                                capture_output=True, check=True, timeout=10)
        ready, discovery, tools, pong = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertEqual(ready["protocolVersion"], "2025-06-18")
        self.assertEqual(discovery, {"supportedVersions": ["2026-07-28"], "capabilities": {"tools": {}}})
        self.assertEqual([t["name"] for t in tools["tools"]],
                         ["osf_search", "osf_fetch", "osf_files", "osf_contributors", "osf_compare"])
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools["tools"]))
        self.assertEqual(pong, {})

    def test_no_extra_arguments_or_unknown_methods(self):
        with patch("osf_api._read") as read:
            for name, args in [("write", {}), ("osf_fetch", {"kind": "project"}),
                               ("osf_search", {"kind": "project", "query": "map", "limit": False}),
                               ("osf_fetch", {"kind": "project", "identifier": "abc12", "token": "x"})]:
                reply = server.dispatch(request("tools/call", name=name, arguments=args))
                self.assertEqual(reply["error"]["code"], -32602)
            self.assertEqual(server.dispatch(request("other"))["error"]["code"], -32601)
            self.assertEqual(server.dispatch(b'{')["error"]["code"], -32700)
            read.assert_not_called()

    def test_shared_schemas_reject_bad_requests_before_contacting_osf(self):
        with patch("osf_api._read") as read:
            for args in [{"page": True}, {"page": 1001}, {"folder_id": None}, {"folder_id": "../data"},
                         {"limit": "5"}, {"limit": 11}, {"kind": "user"}, {"identifier": ["abc12"]}]:
                params = {"kind": "registration", "identifier": "abc12", **args}
                result = server.dispatch(request("tools/call", name="osf_files", arguments=params))
                self.assertEqual(result["error"]["code"], -32602)
            read.assert_not_called()

    def test_files_and_contributors_dispatch(self):
        args = {"kind": "project", "identifier": "abc12", "page": 2}
        for name in ("files", "contributors"):
            data = {"results": [{"name": "Example"}]}
            with patch(f"osf_api.{name}", return_value=data) as fn:
                response = server.dispatch(request("tools/call", name="osf_" + name, arguments=args))
                fn.assert_called_once_with(**args)
                self.assertEqual(response["result"]["structuredContent"], data)
                self.assertFalse(response["result"]["isError"])

    def test_safe_tool_error(self):
        reply = server.dispatch(request("tools/call", name="osf_fetch",
                                        arguments={"kind": "project", "identifier": "../bad"}))
        self.assertTrue(reply["result"]["isError"])
        self.assertNotIn("../bad", str(reply))

    def test_http_contract_and_boundaries(self):
        http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.LocalHandler)
        worker = threading.Thread(target=http.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)

        def send(body, method="POST", **headers):
            conn = HTTPConnection(*http.server_address, timeout=3)
            try:
                conn.request(method, "/mcp", body, {"Content-Type": "application/json", **headers})
                res = conn.getresponse()
                return res.status, res.read()
            finally:
                conn.close()

        status, raw = send(request("server/discover"), **{"MCP-Protocol-Version": "2026-07-28"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["result"]["supportedVersions"], ["2026-07-28"])
        self.assertEqual(send(None, method="GET")[0], 405)
        self.assertEqual(send(request("ping"), Origin="https://example.org")[0], 403)
        self.assertEqual(send(request("ping"), Host="other.invalid")[0], 403)
        self.assertEqual(send(request("ping"), **{"MCP-Protocol-Version": "unknown"})[0], 400)
        self.assertEqual(send(b'{"jsonrpc":"2.0","method":"notifications/initialized"}'), (202, b""))
        data = {"results": [{"id": "abc12", "url": "https://osf.io/abc12/"}], "omitted": 0}
        with patch("osf_api.search", return_value=data) as search:
            status, raw = send(request("tools/call", name="osf_search",
                                       arguments={"kind": "registration", "query": "coast"}))
            search.assert_called_once_with(kind="registration", query="coast")
        self.assertEqual(status, 200)
        result = json.loads(raw)["result"]
        self.assertEqual(result["structuredContent"], data)
        self.assertEqual(json.loads(result["content"][0]["text"]), data)


if __name__ == "__main__":
    unittest.main()
