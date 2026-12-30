"""Synthetic command responses for the two excluded rollout probes."""
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import Mock, call, patch

recovery = runpy.run_path(str(Path(__file__).with_name("verify-recovery.py")))["call"]
registry = runpy.run_path(str(Path(__file__).with_name("verify-registry.py")))["request"]


class ProbeTransport(unittest.TestCase):
    def setUp(self):
        self.pause = self.enterContext(patch.dict(registry.__globals__, sleep=Mock()))["sleep"]

    def request(self, probe=recovery):
        args = ("tools/call", {"name":"fixture", "arguments":{"value":"private-test"}}, "opaque-test")
        return probe(*args) if probe is registry else probe("codex", *args)

    @patch("time.sleep")
    @patch("subprocess.run")
    def test_optional_discovery_stops_on_throttle_before_other_probes(self, run, pause):
        main = runpy.run_path(str(Path(__file__).with_name("verify-registry.py")))["main"]
        hello = {"jsonrpc": "2.0", "id": "init",
                 "result": {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}, "resources": {"listChanged": False}, "prompts": {"listChanged": False}}}}
        run.side_effect = [
            subprocess.CompletedProcess([], 0, json.dumps(hello).encode() + b"\n200", b""),
            subprocess.CompletedProcess([], 0, b"private\n429", b""),
        ]
        with self.assertRaisesRegex(RuntimeError, "^probe HTTP 429$"):
            main()
        self.assertEqual([json.loads(call.kwargs["input"])["method"] for call in run.call_args_list],
                         ["initialize", "resources/list"])
        self.assertEqual(pause.call_count, 2)

    @patch("subprocess.run")
    def test_http_failure_keeps_code_without_request_or_response(self, run):
        for probe in (registry, recovery):
            for status in (403, 429, 502):
                with self.subTest(status=status, probe=probe.__name__):
                    run.reset_mock()
                    run.return_value = subprocess.CompletedProcess([], 0, b"server-detail\n"+str(status).encode(), b"debug")
                    with self.assertRaisesRegex(RuntimeError, f"^probe HTTP {status}$"):
                        self.request(probe)
                    run.assert_called_once()
                    cmd = run.call_args.args[0]
                    self.assertEqual(cmd[:2], ["curl", "-q"])
                    self.assertNotIn("--retry", cmd)
                    self.assertNotIn("opaque-test", str(cmd))
                    self.assertNotIn("private-test", str(cmd))
                    self.assertIn("OSF-regression-healthcheck/1.0", cmd)
                    self.assertIn("@-", cmd)
        self.assertEqual(self.pause.mock_calls, [call(2)] * 3)  # One before each registry request.

    @patch("subprocess.run")
    def test_no_implicit_retry_and_explicit_recovery(self, run):
        good = {"jsonrpc":"2.0", "id":"opaque-test", "result":{"isError":False}}
        run.side_effect = [
            subprocess.CompletedProcess([], 28, b"\n000", b"private-test"),
            subprocess.CompletedProcess([], 0, json.dumps(good).encode()+b"\n200", b""),
        ]
        with self.assertRaisesRegex(RuntimeError, "^probe transport failed$"):
            self.request()
        self.assertEqual(run.call_count, 1)
        self.assertEqual(self.request(), good)
        self.assertEqual(json.loads(run.call_args.kwargs["input"])["id"], "opaque-test")

    @patch("subprocess.run")
    def test_bad_envelope_never_passes_on_200(self, run):
        for raw in (b"html", b"null", b'{"jsonrpc":"2.0","id":"wrong","result":{}}',
                    b'{"jsonrpc":"2.0","id":"opaque-test","result":{},"error":{}}',
                    b'{"jsonrpc":"2.0","id":"opaque-test"}'):
            with self.subTest(raw=raw):
                run.return_value = subprocess.CompletedProcess([], 0, raw+b"\n200", b"")
                with self.assertRaisesRegex(RuntimeError, "^probe protocol failed$"):
                    self.request()

    @patch("subprocess.run")
    def test_discovery_throttle_stops_before_corrected_fetch(self, run):
        main = runpy.run_path(str(Path(__file__).with_name("verify-recovery.py")))["main"]
        rejected = {"jsonrpc": "2.0", "id": "unknown", "error": {
            "code": -32602, "message": "Use tools/list", "data": {"reason": "unknown_tool"}}}
        run.side_effect = [
            subprocess.CompletedProcess([], 0, json.dumps(rejected).encode()+b"\n200", b""),
            subprocess.CompletedProcess([], 0, b"private-test\n429", b""),
        ]
        with self.assertRaisesRegex(RuntimeError, "^probe HTTP 429$"):
            main()
        self.assertEqual(run.call_count, 2)
        self.assertEqual(json.loads(run.call_args.kwargs["input"])["method"], "tools/list")

    @patch("subprocess.run")
    def test_expected_refusal_is_returned_for_specific_assertions(self, run):
        err = {"jsonrpc":"2.0", "id":"opaque-test", "error":{"code":-32602}}
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(err).encode()+b"\n200", b"")
        self.assertEqual(self.request(registry), err)


class RecoveryIntegrity(unittest.TestCase):
    def setUp(self):
        import copy
        self.copy = copy.deepcopy
        self.main = runpy.run_path(str(Path(__file__).with_name("verify-recovery.py")))["main"]
        self.tools = json.loads((Path(__file__).parents[1] / "study-ledger" / "tools.json").read_text())
        self.record = {"kind": "registration", "id": "h79ws", "withdrawn": False,
                       "title": "Synthetic", "api_url": "https://api.osf.io/v2/registrations/h79ws/"}
        self.good = {"result": {"isError": False, "structuredContent": self.record,
                                "content": [{"type": "text", "text": json.dumps(self.record)}]}}
        self.replies = [{"error": {"code": -32602, "data": {"reason": "unknown_tool"},
                                   "message": "Use tools/list"}},
                        {"result": {"tools": self.tools}}, self.good,
                        {"result": {"isError": True, "_meta": {"diagnosticReason": "invalid_identifier"},
                                    "content": [{"type": "text", "text": "Rejected"}]}}, self.copy(self.good)]

    def trace(self, replies):
        import contextlib
        import io
        from unittest.mock import Mock
        call = Mock(side_effect=replies)
        with patch.dict(self.main.__globals__, call=call), contextlib.redirect_stdout(io.StringIO()):
            self.main()
        self.assertEqual(call.call_count, 5)

    def test_incomplete_or_unsafe_discovery_blocks_recovery(self):
        for variant in ("missing", "duplicate", "destructive", "input"):
            replies = self.copy(self.replies)
            tools = replies[1]["result"]["tools"]
            if variant == "missing":
                tools[:] = [t for t in tools if t["name"] == "osf_fetch"]
            elif variant == "duplicate":
                tools.append(tools[0])
            elif variant == "destructive":
                tools[0]["annotations"]["destructiveHint"] = True
            else:
                tools[0]["inputSchema"]["type"] = "string"
            with self.subTest(variant=variant), self.assertRaises((AssertionError, ValueError)):
                self.trace(replies)
        self.trace(self.replies)

    def test_same_id_is_insufficient_on_both_routes_and_refusal_carries_no_data(self):
        for index in (2, 4):
            for field, value in [("withdrawn", True), ("kind", "project"), ("title", " "),
                                 ("api_url", "https://example.invalid/"), ("text", "{}")]:
                replies = self.copy(self.replies)
                result = replies[index]["result"]
                if field == "text":
                    result["content"][0]["text"] = value
                else:
                    result["structuredContent"][field] = value
                    result["content"][0]["text"] = json.dumps(result["structuredContent"])
                with self.subTest(index=index, field=field), self.assertRaises((AssertionError, ValueError)):
                    self.trace(replies)
        replies = self.copy(self.replies)
        replies[3]["result"]["structuredContent"] = self.record
        with self.assertRaises((AssertionError, ValueError)):
            self.trace(replies)
        self.trace(self.replies)

    @patch("subprocess.run")
    def test_header_and_http_200_tool_throttle_are_redacted_and_stop(self, run):
        throttled = {"jsonrpc": "2.0", "id": "probe", "result": {"isError": True,
                     "_meta": {"rateLimited": True, "retryAfterSeconds": 3600}}}
        for raw, pattern in [(b"private\n429\tSun, 02 Jan 2050 04:00:00 GMT", "2050-01-02T04:00:00"),
                             (b"private\n429\t3600", "retry_not_before="),
                             (b"private\n429\tinvalid private", "^probe HTTP 429$"),
                             (json.dumps(throttled).encode()+b"\n200\t", "tool throttle.*retry_not_before=")]:
            run.reset_mock()
            run.return_value = subprocess.CompletedProcess([], 0, raw, b"private")
            with self.subTest(pattern=pattern), self.assertRaisesRegex(RuntimeError, pattern) as err:
                recovery("codex", "tools/list", {}, "probe")
            self.assertNotIn("private", str(err.exception))
            run.assert_called_once()

    def test_cli_never_calls_during_cooldown_or_echoes_unexpected_errors(self):
        from unittest.mock import Mock
        entry = recovery.__globals__["run_cli"]
        main = Mock(side_effect=KeyError("private"))
        with patch("sys.argv", ["probe", "--not-before", "2099-01-01T00:00:00Z"]):
            with self.assertRaisesRegex(SystemExit, "^probe skipped_cooldown$"):
                entry(main)
        main.assert_not_called()
        with patch("sys.argv", ["probe", "--not-before", "2020-01-01T00:00:00Z"]):
            with self.assertRaisesRegex(SystemExit, "^probe content or protocol failed$"):
                entry(main)
        main.assert_called_once()
