import json
import unittest
from unittest.mock import Mock, patch

import deepseek_bridge as bridge
import osf_api
import server


def request(name="osf_search", raw='{"kind":"project","query":"coastal"}', cid="call-1"):
    return {"id": cid, "type": "function", "function": {"name": name, "arguments": raw}}


def completion(calls=None):
    msg = {"role": "assistant", "content": "summary"}
    if calls is not None:
        msg.update(tool_calls=calls, content=None)
    return {"choices": [{"message": msg, "finish_reason": "tool_calls" if calls else "stop"}]}


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.read = self.enterContext(patch("osf_api._read", return_value={"data": []}))

    def test_detached_schemas(self):
        tools = bridge.function_tools()
        self.assertEqual([t["function"]["name"] for t in tools],
                         [t["name"] for t in server.TOOLS if t["annotations"]["readOnlyHint"]])
        for spec in tools:
            self.assertEqual(spec["type"], "function")
            self.assertEqual(set(spec["function"]), {"name", "description", "parameters"})
        tools[0]["function"]["parameters"].clear()
        self.assertTrue(server.TOOLS[0]["inputSchema"])

    def test_parallel_results_keep_call_ids(self):
        calls = [request(), request(raw='{"kind":"preprint","query":"coastal"}', cid="c2")]
        send = Mock(side_effect=[completion(calls), completion()])
        approve = Mock(return_value=True)
        self.assertEqual(bridge.answer("coastal", send=send, approve=approve), "summary")
        first, second = [c.args[0] for c in send.call_args_list]
        self.assertEqual(first["tools"], bridge.function_tools())
        self.assertNotIn("tools", second)
        self.assertEqual(second["messages"][2]["tool_calls"], calls)
        replies = second["messages"][3:]
        self.assertEqual([m["tool_call_id"] for m in replies], ["call-1", "c2"])
        for m in replies:
            self.assertEqual(m["role"], "tool")
            self.assertEqual(json.loads(m["content"])["results"], [])
        self.assertEqual(self.read.call_count, 2)
        self.assertEqual(approve.call_count, 2)

    def test_no_tool_round(self):
        send = Mock(return_value=completion())
        self.assertEqual(bridge.answer("hello", send=send, approve=None), "summary")
        self.assertEqual(send.call_count, 1)
        self.read.assert_not_called()

    def test_compact_unicode_reply_preserves_lookup_and_approval(self):
        row = {"id": "abcde", "title": "公共数据 — étude de cas", "tags": ["東京", "京都"]}
        result = {"isError": False, "structuredContent": {"results": [row]}}
        approval = Mock(return_value=True)
        with patch.object(server, "dispatch", return_value={"result": result}) as dispatch:
            message = bridge.tool_message(request(), approve=approval)
        dispatch.assert_called_once()
        approval.assert_called_once_with("osf_search", {"kind": "project", "query": "coastal"})
        self.assertEqual(message["tool_call_id"], "call-1")
        self.assertEqual(json.loads(message["content"]), result["structuredContent"])
        self.assertLess(len(message["content"].encode()), len(json.dumps(result["structuredContent"]).encode()))

    def test_unpaired_surrogate_stays_escaped_in_utf8_reply(self):
        result = {"isError": False, "structuredContent": {"title": "\ud800"}}
        with patch.object(server, "dispatch", return_value={"result": result}):
            message = bridge.tool_message(request(), approve=lambda *_: True)
        self.assertEqual(json.loads(message["content"].encode()), result["structuredContent"])

    def test_invalid_calls_never_dispatched(self):
        approve = Mock(return_value=True)
        for call in (request("shell"), request(raw=[]), request(raw="{"), request(raw="x"*8193),
                     request(raw='{"kind":"project","query":"x","query":"y"}'),
                     request(raw='{"kind":"project","query":"x","limit":true}'),
                     request(raw='{"kind":"project","query":"x","token":"secret"}')):
            with self.subTest(call=call):
                msg = bridge.tool_message(call, approve=approve)
                self.assertIn("error", json.loads(msg["content"]))
                self.assertNotIn("secret", msg["content"])
        approve.assert_not_called()
        self.read.assert_not_called()

    def test_approval_requires_true(self):
        for decision in (False, None, "yes"):
            approve = Mock(return_value=decision)
            msg = bridge.tool_message(request(), approve=approve)
            approve.assert_called_once_with("osf_search", {"kind": "project", "query": "coastal"})
            self.assertIn("error", json.loads(msg["content"]))
        self.read.assert_not_called()

    def test_limit_and_missing_id(self):
        with self.assertRaises(ValueError):
            bridge.tool_message(request(cid=None), approve=lambda *_: True)
        with self.assertRaises(ValueError):
            bridge.answer("coastal", send=lambda _: completion([request()] * 6), approve=lambda *_: True)
        self.read.assert_not_called()

    def test_duplicate_id_rejected_before_any_lookup(self):
        with self.assertRaises(ValueError):
            bridge.answer("coastal", send=lambda _: completion([request()] * 2), approve=lambda *_: True)
        self.read.assert_not_called()

    def test_tool_failure_returns_json_error(self):
        self.read.side_effect = osf_api.OSFError("Unavailable")
        msg = bridge.tool_message(request(), approve=lambda *_: True)
        self.assertEqual(json.loads(msg["content"]), {"error": "Unavailable"})
