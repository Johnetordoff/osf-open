"""K01–K05. Exercise the new source and extracted public adapters without network."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import OpenerDirector
from zipfile import ZipFile

from openosf_public import _load
from scripts import build_public_clients

ROOT = Path(__file__).resolve().parents[1]
transport = _load("public_test", ROOT / "openosf/public.py")


def adapter(ledger=True, *, public=True):
    source = ROOT / "study-ledger" if ledger else ROOT
    api = _load("osf_api", source / "osf_api.py")
    if public:
        transport.connect(api)
    return api


def record(kind, guid, **extra):
    return {"id": guid, "type": kind, "attributes": {"public": True, **extra}}


def reply(data, **other):
    return io.BytesIO(json.dumps({"data": data, **other}).encode())


class PublicTests(unittest.TestCase):
    def test_link_bounds_preserve_omissions_and_bare_doi(self):
        longest = "https://example.org/".ljust(1024, "a")
        doi = "10.17605/OSF.IO/PG3NY"
        item = record("preprints", "paper_v1",
                      data_links=[longest, longest + "a"],
                      prereg_links=[doi] + [longest + "?id_token=synthetic"] * 9 + [longest])
        for ledger in (True, False):
            api = adapter(ledger)
            with self.subTest(ledger=ledger), patch.object(api._http, "open", return_value=reply(item)):
                result = api.fetch("preprint", "paper_v1")
                self.assertEqual(result["data_links"], [longest])
                self.assertEqual(result["prereg_links"], ["https://doi.org/" + doi])
                self.assertTrue(result["truncated"])

    def test_malformed_metadata_fails_cleanly_then_recovers(self):
        for ledger in (True, False):
            api = adapter(ledger)
            for invalid in (None, "synthetic", 42, []):
                item = record("nodes", "abc12")
                item["attributes"] = invalid
                with self.subTest(ledger=ledger, invalid=invalid), patch.object(api._http, "open") as get:
                    get.side_effect = [reply(invalid), reply(item), reply(record("nodes", "abc12"))]
                    for _ in range(2):
                        with self.assertRaises(api.OSFError) as error:
                            api.fetch("project", "abc12")
                        self.assertNotIn("synthetic", str(error.exception))
                    self.assertEqual(api.fetch("project", "abc12")["id"], "abc12")
                    self.assertEqual(get.call_count, 3)

    def test_sensitive_links_are_omitted_in_direct_and_packaged_reads(self):
        safe = "https://doi.org/10.1234/test"
        for ledger in (True, False):
            for public in (True, False):
                api = adapter(ledger, public=public)
                with self.subTest(ledger=ledger, public=public):
                    item = record("preprints", "paper_v1",
                                  data_links=[safe + "#key=synthetic", safe + "#access_token%3Dsynthetic",
                                              safe + "#methods"],
                                  prereg_links=[safe + "?refresh_token=synthetic", safe + "?client_secret=synthetic",
                                                safe + "?apiKey=synthetic", safe + "?api-key=synthetic",
                                                safe + "?X-Amz-Signature=synthetic", safe + "?SIG=synthetic",
                                                safe + "?x-goog-%73ignature=synthetic", safe + "?password=synthetic"])
                    item["links"] = {"preprint_doi": safe + "?%69d_token=synthetic"}
                    fixed = record("preprints", "paper_v1", prereg_links=[safe])
                    fixed["links"] = {"preprint_doi": safe}
                    with patch.object(api._http, "open", side_effect=[reply(item), reply(fixed)]) as get:
                        result = api.fetch("preprint", "paper_v1")
                        self.assertNotIn("synthetic", json.dumps(result))
                        self.assertTrue(result["truncated"])
                        self.assertEqual(result["data_links"], [safe + "#methods"])
                        self.assertEqual(result["prereg_links"], [])
                        self.assertNotIn("preprint_doi", result)
                        restored = api.fetch("preprint", "paper_v1")
                        self.assertEqual(restored["id"], "paper_v1")
                        self.assertEqual(restored["preprint_doi"], safe)
                        self.assertEqual(restored["prereg_links"], [safe])
                        self.assertEqual(get.call_count, 2)

    def test_conflicting_contributor_references_never_misattribute_credit(self):
        for ledger in (True, False):
            api = adapter(ledger)
            user = {"type": "users", "id": "def34", "attributes": {"full_name": "A. Example"}}
            def row(guid):
                return {"type": "contributors", "attributes": {"bibliographic": True},
                        "embeds": {"users": {"data": user}},
                        "relationships": {"users": {"data": {"type": "users", "id": guid}}}}

            with self.subTest(ledger=ledger), patch.object(api._http, "open", side_effect=[
                    reply(record("nodes", "abc12")), reply([row("xyz99"), row({}), row("DEF34")])]):
                page = api.contributors("project", "abc12")
                self.assertEqual(page["omitted"], 2)
                self.assertEqual(page["results"], [
                    {"id": "def34", "name": "A. Example", "bibliographic": True, "url": "https://osf.io/def34/"}])

    def test_canonical_references_resolve_identically_across_adapters(self):
        base = "https://api.osf.io/v2/"
        doi = "10.17605/OSF.IO/PG3NY"
        cases = [
            ("project", base + "nodes/abc12/", "nodes", "abc12"),
            ("registration", base + "registrations/PG3NY", "registrations", "pg3ny"),
            ("preprint", base + "preprints/paper_v1/", "preprints", "paper_v1"),
            ("registration", doi, "registrations", "pg3ny"),
            ("registration", "https://doi.org/" + doi, "registrations", "pg3ny"),
        ]
        for ledger in (False, True):
            for public in (False, True):
                api = adapter(ledger, public=public)
                for kind, source, endpoint, guid in cases:
                    with self.subTest(ledger=ledger, public=public, source=source):
                        response = reply(record(endpoint, guid))
                        with patch.object(api._http, "open", return_value=response) as get:
                            result = api.fetch(kind, source)
                        get.assert_called_once()
                        self.assertEqual(get.call_args.args[0].full_url, f"{base}{endpoint}/{guid}/")
                        self.assertEqual(result["id"], guid)

    def test_invalid_references_never_send_requests(self):
        link = "https://api.osf.io/v2/nodes/abc12/"
        doi = "10.17605/OSF.IO/abc12"
        for ledger in (False, True):
            api = adapter(ledger, public=False)
            with patch.object(api._http, "open") as get:
                for kind, source in [
                        ("registration", link), ("project", doi), ("preprint", doi),
                        ("project", link + "?view_only=secret"), ("project", link + "#secret"),
                        ("project", link.replace("api.", "user@api.")),
                        ("project", link.replace("osf.io", "osf.io.example")),
                        ("registration", doi + "_v1"), ("registration", doi + "?token=secret"),
                        ("registration", doi.replace("17605", "31234"))]:
                    with self.subTest(ledger=ledger, source=source):
                        with self.assertRaises(api.OSFError) as err:
                            api.fetch(kind, source)
                        self.assertNotIn("secret", str(err.exception))
                get.assert_not_called()

    def test_K01_pagination_versions_without_following_links(self):
        cases = json.loads((ROOT / "study-ledger/tests/pagination.json").read_text())
        for ledger in (True, False):
            for public in (True, False):
                api = adapter(ledger, public=public)
                for fields, expected in cases:
                    with self.subTest(ledger=ledger, public=public, fields=fields):
                        links = {**fields.get("links", {}), "next": "https://example.invalid/private"}
                        response = reply([], **{**fields, "links": links})
                        with patch.object(api._http, "open", return_value=response) as get:
                            page = api.search("registration", "plan")
                        self.assertEqual((page["total"], page["next_page"]), (expected, 2))
                        self.assertNotIn("example.invalid", str(page))
                        get.assert_called_once()

    def test_transport_keeps_original_pagination_metadata(self):
        fields = {"meta": {"total": 7}, "links": {"meta": {"total": 4}}}
        for ledger in (True, False):
            api = adapter(ledger)
            with self.subTest(ledger=ledger), patch.object(api._http, "open", return_value=reply([], **fields)):
                payload = api._read("nodes/")
                self.assertEqual(payload, {"data": [], **fields})
                self.assertEqual(transport.total_count(payload), 7)

    def test_K03_registration_doi_normalization_and_withdrawal(self):
        api = adapter()
        canonical = "https://doi.org/10.17605/OSF.IO/PG3NY"
        # Two valid dates are insufficient without a matching preregistration.
        for link, withdrawn, result, chronology, days in [
            (canonical, False, "explicit", "registration_before_publication", 18),
            ("10.17605/OSF.IO/PG3NY", False, "explicit", "registration_before_publication", 18),
            ("10.17605/OSF.IO/PG3NA", False, "unconfirmed", "unconfirmed_study_identity", None),
            ("https://doi.org.evil/10.17605/OSF.IO/pg3ny", False, "unconfirmed", "unconfirmed_study_identity", None),
            (canonical, True, "withdrawn", "withdrawn", None),
        ]:
            with self.subTest(link=link, withdrawn=withdrawn), patch.object(api._http, "open", side_effect=[
                    reply(record("registrations", "pg3ny", withdrawn=withdrawn,
                                 doi="10.17605/OSF.IO/PG3NY", date_registered="2026-01-01")),
                    reply(record("preprints", "paper_v1", prereg_links=[link],
                                 date_published="2026-01-19"))]) as get:
                out = api.compare("pg3ny", "paper_v1")
                self.assertEqual(out["link_status"], result)
                self.assertEqual(out["chronology_status"], chronology)
                self.assertEqual(out["publication_minus_registration_days"], days)
                self.assertEqual(out["matching_prereg_link"], canonical if result == "explicit" else None)
                self.assertEqual(get.call_count, 2)

    def test_K04_deny_untrusted_targets_and_secrets(self):
        with patch.object(OpenerDirector, "open") as get:
            for path in ["users/me/", "nodes/abc12/?view_only=secret",
                         "https://example.invalid", "nodes/../abc12/", "nodes/abc12/#x",
                         "nodes/abc12/files/osfstorage/../../", "nodes/?page=1&page=2",
                         "nodes/abc12/?token=secret", "nodes/abc12/?%61ccess_token=secret"]:
                with self.assertRaises(transport.MetadataError) as err:
                    transport.read_metadata(path)
                self.assertNotIn("secret", str(err.exception))
            get.assert_not_called()

    def test_private_title_search_stops_before_transport(self):
        queries = [
            "Bearer synthetic", "client_secret=synthetic", "view_only=synthetic",
            "https://osf.io/abc12/?key=synthetic", "Authorization: Basic synthetic",
            "private API-Key: synthetic", "PASSWORD = synthetic", "X-Amz-Signature=synthetic",
            "contact synthetic@example.org", "id_token:synthetic", "refresh-token=synthetic",
        ]
        with patch.object(OpenerDirector, "open") as get:
            for query in queries:
                with self.assertRaises(transport.MetadataError) as error:
                    transport.read_metadata("nodes/?" + urlencode({"filter[title][icontains]": query}))
                self.assertNotIn("synthetic", str(error.exception))
            for ledger in (False, True):
                for public in (False, True):
                    api = adapter(ledger, public=public)
                    for query in queries:
                        with self.subTest(ledger=ledger, public=public, query=query):
                            with self.assertRaises(api.OSFError) as error:
                                api.search("project", query)
                            self.assertNotIn("synthetic", str(error.exception))
            get.assert_not_called()

    def test_K04_anon_visibility_redaction_size_and_format(self):
        for ledger in (True, False):
            api = adapter(ledger)
            with patch.object(api._http, "open") as get:
                get.return_value = reply(record("nodes", "abc12", data_links=[
                    "https://example.org/?client_secret=secret", "https://example.org/#key=secret"]))
                public = api.fetch("project", "abc12")
                self.assertTrue(public["truncated"])
                self.assertNotIn("secret", json.dumps(public))
                for bad in [reply(record("nodes", "abc12", public=False)),
                            reply(record("nodes", "abc12", embargoed=True)),
                            io.BytesIO(b'{"data":{},"errors":[{}]}'),
                            io.BytesIO(b"x" * (transport.MAX_BYTES + 1)), io.BytesIO(b"<!DOCTYPE html>")]:
                    get.return_value = bad
                    with self.assertRaises(api.OSFError):
                        api.fetch("project", "abc12")
                    self.assertTrue(bad.closed)

    def test_public_kit_throttle_exposes_only_a_valid_delay_and_allows_a_later_read(self):
        api = adapter(ledger=False)
        for delay in ("14400", "Thu, 01 Jan 2099 00:00:00 GMT", "sensitive"):
            with self.subTest(delay=delay), patch.object(api._http, "open") as get:
                get.side_effect = [HTTPError("redacted", 429, "redacted", {"Retry-After": delay}, None),
                                   reply(record("nodes", "abc12"))]
                with self.assertRaises(api.OSFError) as err:
                    api.fetch("project", "abc12")
                get.assert_called_once()
                message = str(err.exception)
                self.assertNotIn("redacted", message)
                if delay == "sensitive":
                    self.assertEqual(message, "OSF rate limit reached. Please try again later.")
                else:
                    self.assertRegex(message, r"^OSF rate limit reached\. Retry after [0-9]+ seconds\.$")
                    self.assertGreaterEqual(int(message.split()[-2]), 14400)
                self.assertEqual(api.fetch("project", "abc12")["id"], "abc12")

    @patch("time.sleep")
    def test_K05_rate_limits_and_timeout_do_not_leak(self, sleep):
        for ledger in (True, False):
            api = adapter(ledger)
            with patch.object(api._http, "open") as get:
                get.side_effect = [HTTPError("dummy", 429, "secret", {"Retry-After": "1"}, None),
                                   reply(record("nodes", "abc12"))]
                if ledger:
                    self.assertEqual(api.fetch("project", "abc12")["id"], "abc12")
                    sleep.assert_called_once_with(1)
                else:
                    with self.assertRaisesRegex(api.OSFError, "rate limit"):
                        api.fetch("project", "abc12")
                self.assertEqual(get.call_count, 2 if ledger else 1)
                for exc in [TimeoutError("secret"), HTTPError("dummy", 302, "secret", {}, None),
                            HTTPError("dummy", 429, "secret", {"Retry-After": "600"}, None)]:
                    get.reset_mock()
                    get.side_effect = exc
                    with self.assertRaises(api.OSFError) as err:
                        api.fetch("project", "abc12")
                    self.assertNotIn("secret", str(err.exception))
                    get.assert_called_once()


# A fresh interpreter exercises the launcher's actual routing, schema checks,
# adapter, projection and stdout. Only the final HTTPS operation is simulated.
DRIVER = r"""
from io import BytesIO
import json, runpy, sys, time
from urllib.request import OpenerDirector

def offline(event, args):
    if event.startswith('socket.'):
        raise RuntimeError('No network in this fixture')
sys.addaudithook(offline)
def get(self, request, timeout):
    assert not {'openosf.session', 'openosf.oauth', 'openosf.api'}.intersection(sys.modules)
    assert request.get_method() == 'GET'
    assert not request.has_header('Authorization') and not request.has_header('Cookie')
    assert request.get_header('User-agent').startswith('OpenOSF-public/')
    assert request.full_url.startswith('https://api.osf.io/v2/')
    path = request.full_url.split('/v2/')[1].split('?')[0]
    base = {"type": "nodes", "id": "abc12", "attributes": {"public": True, "title": "Example"}}
    data = {
        "nodes/": [base], "nodes/abc12/": base,
        "nodes/abc12/contributors/": [{"type":"contributors","attributes":{"unregistered_contributor":"Example"}}],
        "nodes/abc12/files/osfstorage/": [{"type":"files","id":"a"*24,"attributes":{"name":"a.pdf","provider":"osfstorage","kind":"file"}}],
        "registrations/pg3ny/": {"type":"registrations","id":"pg3ny","attributes":{"public":True,"date_registered":"2026-01-01"}},
        "preprints/other_v1/": {"type":"preprints","id":"other_v1","attributes":{"public":True,"prereg_links":["10.17605/OSF.IO/PG3NA"],"date_published":"2026-01-19"}},
        "preprints/paper_v1/": {"type":"preprints","id":"paper_v1","attributes":{"public":True,"prereg_links":["10.17605/OSF.IO/PG3NY"],"date_published":"2026-01-19"}},
    }[path]
    print(path, file=sys.stderr)
    return BytesIO(json.dumps({"data":data,"meta":{"total":1}}).encode())
OpenerDirector.open=get
time.sleep=lambda _:None
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name="__main__")
"""


class DistributionTests(unittest.TestCase):
    def invoke(self, root, *args, data=""):
        with tempfile.TemporaryDirectory() as cwd:
            run = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", DRIVER,
                                  str(root / "openosf_public.py"), *args],
                cwd=cwd, input=data, text=True, capture_output=True, timeout=15,
                env={**os.environ, "OSF_TOKEN": "fixture-secret", "OSF_PROJECT": "secret"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn("fixture-secret", run.stdout + run.stderr)
        return run.stdout, run.stderr.splitlines()

    def test_K01_K02_source_and_clean_public_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            file = build_public_clients.build(base)
            data = file.read_bytes()
            self.assertEqual(build_public_clients.build(base).read_bytes(), data)
            with ZipFile(file) as archive:
                self.assertEqual([name for name in archive.namelist() if "/openosf/" in name],
                                 ["openosf-public/openosf/public.py"])
                archive.extractall(base)
            for root in [ROOT, base / "openosf-public"]:
                output, paths = self.invoke(root, "kit", "study", "project", "abc12")
                self.assertEqual(json.loads(output)["files"]["results"][0]["name"], "a.pdf")
                self.assertEqual(len(paths), 3)
                for name in ("ledger", "plugin"):
                    project = {"kind": "project", "identifier": "abc12"}
                    args = {"osf_search": {"kind": "project", "query": "Example"}, "osf_fetch": project,
                            "osf_contributors": project, "osf_files": project}
                    if name == "ledger":
                        args["osf_compare"] = {"registration": "pg3ny", "preprint": "paper_v1"}
                    frames = [{"method": "tools/list"}] + [
                        {"method": "tools/call", "params": {"name": tool, "arguments": params}}
                        for tool, params in args.items()]
                    raw = "".join(json.dumps({"id": i, "jsonrpc": "2.0", **f}) + "\n" for i,f in enumerate(frames))
                    output, paths = self.invoke(root, name, data=raw)
                    tools, *responses = [json.loads(s)["result"] for s in output.splitlines()]
                    self.assertEqual({tool["name"] for tool in tools["tools"]}, set(args))
                    self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools["tools"]))
                    self.assertEqual(len(paths), 8 if name == "ledger" else 6)
                    self.assertEqual(len(responses), len(args))
                    for result in responses:
                        self.assertFalse(result["isError"])
                        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
                    if name == "ledger":
                        comparison = responses[-1]["structuredContent"]
                        self.assertEqual(comparison["link_status"], "explicit")
                        self.assertEqual(comparison["publication_minus_registration_days"], 18)

    def test_K03_unrelated_paper_has_no_timeline_in_source_or_bundle(self):
        frame = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "osf_compare",
                            "arguments": {"registration": "pg3ny", "preprint": "other_v1"}}}
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            with ZipFile(build_public_clients.build(base)) as archive:
                archive.extractall(base)
            for root in (ROOT, base / "openosf-public"):
                with self.subTest(root=root):
                    output, paths = self.invoke(root, "ledger", data=json.dumps(frame) + "\n")
                    self.assertEqual(paths, ["registrations/pg3ny/", "preprints/other_v1/"])
                    result = json.loads(output)["result"]
                    self.assertFalse(result["isError"])
                    data = result["structuredContent"]
                    self.assertEqual(json.loads(result["content"][0]["text"]), data)
                    self.assertEqual(data["link_status"], "unconfirmed")
                    self.assertEqual(data["chronology_status"], "unconfirmed_study_identity")
                    self.assertIsNone(data["publication_minus_registration_days"])
                    self.assertIsNone(data["matching_prereg_link"])
