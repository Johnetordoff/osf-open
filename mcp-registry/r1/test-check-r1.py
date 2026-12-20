"""No network required. Run with python3 -B test-check-r1.py."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

spec = importlib.util.spec_from_file_location("check_r1", Path(__file__).with_name("check-r1.py"))
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def responses():
    doi = "10.1234/example+test"
    row = dict(source="DataCite", campusKeys=["019"], campuses=["Example"],
               organizationIDs=["000000000"], doi=doi, id="dc:" + doi, title="Title",
               url="https://doi.org/10.1234/example%2Btest", authors=["A"], language="en")
    campus = dict(key="019", name="Example", organizations={"000000000": "Example"},
                  example=dict(doi=doi, query="unused-private-literal", ror="000000000"))
    return [
        dict(language="ar", total=1, campuses=[campus]),
        dict(language="ar", requested=1, queried=1, partial=False, failed=[], records=[copy.deepcopy(row)]),
        dict(language="ar", record=row, translation=dict(schema="r1-finder-translation/1",
             target="zh", fields=["title"], original=copy.deepcopy(row), prompt="Translate")),
    ]


class Response(io.BytesIO):
    status = 200
    url = cli.ENDPOINT


class TestCheck(unittest.TestCase):
    def run_fixture(self, answers):
        calls = []

        def send(req, timeout):
            self.assertEqual(req.full_url, cli.ENDPOINT)
            self.assertEqual(req.get_header("X-finder-test"), "on-demand")
            packet = json.loads(req.data)
            calls.append(packet["params"])
            data = answers[len(calls)-1]
            if isinstance(data, BaseException):
                raise data
            return Response(json.dumps(dict(jsonrpc="2.0", id=packet["id"],
                result=dict(isError="error" in data, structuredContent=data))).encode())

        args = ["019", "--language", "ar", "--target", "zh"]
        if len(answers) < 3:
            args.insert(1, "020")
        text = io.StringIO()
        with patch.object(cli.request, "build_opener") as create, contextlib.redirect_stdout(text):
            create.return_value.open.side_effect = send
            code = cli.main(args)
        self.assertNotIn("unused-private-literal", text.getvalue())
        self.assertNotIn("10.1234", text.getvalue())
        return code, json.loads(text.getvalue()), calls

    def test_round_trip(self):
        status, info, calls = self.run_fixture(responses())
        self.assertEqual(status, 0)
        self.assertEqual(info["status"], "pass")
        self.assertEqual([c["name"] for c in calls], ["r1_campuses", "r1_search", "r1_record"])
        self.assertEqual(calls[1]["arguments"]["campuses"], ["019"])
        self.assertEqual(calls[1]["arguments"]["limit"], 4)
        self.assertEqual(calls[1]["arguments"]["source"], "dc")

    def test_early_stop(self):
        for signal in ({"error":"limit"}, {"cooldown":True}, HTTPError(cli.ENDPOINT,429,"",{},None),
                       HTTPError(cli.ENDPOINT,503,"",{},None)):
            code, info, calls = self.run_fixture([responses()[0], signal])
            self.assertEqual((code, info["status"], len(calls)), (3, "cooldown", 2))

    def test_wrong_record_or_translation(self):
        for key, value in [("campuses", ["Wrong"]), ("campusKeys", ["020"]),
                           ("title", "Changed"), ("url", "https://example.org/"),
                           ("organizationIDs", ["000000001"]), ("doi","10.1111/other")]:
            data = responses()
            data[-1]["record"][key] = value
            self.assertEqual(self.run_fixture(data)[0], 1)
        data = responses()
        data[-1]["translation"]["original"]["title"] = "Edited"
        self.assertEqual(self.run_fixture(data)[1]["reason"], "handoff-changed")

    def test_fail_closed_on_partial_or_error(self):
        for answer in ({"language":"ar","queried":0,"requested":1,"partial":True},
                       {"error":"unused-private-literal"}, {}, TimeoutError()):
            code, _, calls = self.run_fixture([responses()[0], answer])
            self.assertEqual((code,len(calls)),(1,2))

    def test_bad_inputs_before_network(self):
        for args in (["0"], ["188"], ["019","019"], ["001","002","003","004","005"]):
            with patch.object(cli.request, "build_opener") as create, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    cli.main(args)
                create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
