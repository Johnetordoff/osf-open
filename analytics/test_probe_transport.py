"""Synthetic command responses for the two excluded rollout probes."""
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch

recovery = runpy.run_path(str(Path(__file__).with_name("verify-recovery.py")))["call"]
registry = runpy.run_path(str(Path(__file__).with_name("verify-registry.py")))["request"]


class ProbeTransport(unittest.TestCase):
    def request(self, probe=recovery):
        args = ("tools/call", {"name":"fixture", "arguments":{"value":"private-test"}}, "opaque-test")
        return probe(*args) if probe is registry else probe("codex", *args)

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
