"""Offline regression tests. No provider connections, account access or file contents."""
import contextlib
import importlib.util
import io
import json
import subprocess
from threading import Barrier
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("provider_checks", Path(__file__).with_name("provider_checks.py"))
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


def indexed_work(url):
    for work, source, landing in qa.WORKS.values():
        if url == f"https://api.openalex.org/works/{work}?select=id%2Cdisplay_name%2Cpublication_year%2Clocations":
            return {"id": "https://openalex.org/" + work, "display_name": "Example",
                    "locations": [{"source": {"id": "https://openalex.org/" + source},
                                   "landing_page_url": landing}]}
    raise AssertionError("Unexpected upstream or query")


class ProviderChecks(unittest.TestCase):
    def setUp(self):
        self.zenodo = self.enterContext(patch.object(qa.zenodo, "request_json", return_value={
            "id": 25233199, "metadata": {"title": "Example", "doi": "10.5281/zenodo.25233199",
                                          "communities": [{"id": "eu"}]}}))
        self.graph = self.enterContext(patch.object(qa.openaire, "request_json", return_value={
            "id": qa.GRAPH_ID, "mainTitle": "Example",
            "pids": [{"scheme": "doi", "value": "10.5281/zenodo.13856044"}]}))
        self.index = self.enterContext(patch.object(qa.institutions, "get", side_effect=indexed_work))
        self.kit = self.enterContext(patch.object(qa.subprocess, "run", return_value=SimpleNamespace(
            returncode=0, stdout=json.dumps({"id": "h79ws", "title": "Example", "kind": "registration",
                                            "withdrawn": False, "date_registered": "2024-01-01"}))))
        self.files = self.enterContext(patch.object(qa, "OSF"))
        self.project = self.files.return_value.__enter__.return_value.project.return_value
        self.project.id = "ezcuj"
        self.project.attributes = {"public": True}
        self.item = SimpleNamespace(id="553e69248c5e4a219919ea54", name="OSC2012.pdf",
                                    provider="osfstorage", size=216945)
        self.project.storage.return_value.resolve.return_value = self.item

    def report(self, exit_code, args=()):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(qa.main(args), exit_code)
        self.assertNotIn("sensitive", output.getvalue())
        return json.loads(output.getvalue())

    def test_exact_pku_citation_and_recovery(self):
        record = {"id": "doi:10.18170/DVN/SXBFQM", "version": "1.0",
                  "source": "https://doi.org/10.18170/DVN/SXBFQM",
                  "title": "Historical Monitoring Data Set of Air Pollution in Beijing"}
        with patch.object(qa.institutions, "pku_fetch", side_effect=[
                qa.institutions.AdapterError("Provider timed out; no retries"),
                {**record, "id": "doi:10.18170/DVN/WRONG"}, {**record, "version": "2.0"},
                {**record, "title": "Unrelated study"}, {**record, "source": "https://example.invalid/"},
                record]) as read:
            self.assertEqual(qa.check(qa.pku_record), "timeout")
            read.assert_called_once()
            for key in ("id", "version", "title", "source"):
                with self.subTest(field=key):
                    self.assertEqual(qa.check(qa.pku_record), "failed_metadata")
            self.assertEqual(qa.check(qa.pku_record), "passed")
            self.assertEqual(read.call_count, 6)

    def test_explicit_pku_check_surfaces_timeout_and_preserves_other_profiles(self):
        kit = self.kit.return_value
        self.kit.side_effect = [kit, subprocess.TimeoutExpired("sensitive", 20),
                                kit, SimpleNamespace(returncode=0, stdout=b"passed\n")]
        before = qa.run(include_pku=True)
        self.assertEqual(before["pku"], "timeout")
        self.assertTrue(all(v == "passed" for k, v in before.items() if k != "pku"))
        self.assertEqual(self.kit.call_count, 2)
        self.assertEqual(self.kit.call_args.kwargs["timeout"], 20)
        self.assertEqual(qa.run(include_pku=True)["pku"], "passed")
        self.assertEqual(self.kit.call_count, 4)

    def test_pku_worker_cannot_turn_crashes_or_unexpected_output_into_success(self):
        for code, body, status in ((1, b"passed", "failed_adapter"),
                                   (0, b"sensitive\npassed", "failed_adapter"),
                                   (1, b"http_429\n", "http_429"),
                                   (1, b"possible_challenge\n", "possible_challenge")):
            self.kit.side_effect = [self.kit.return_value, SimpleNamespace(returncode=code, stdout=body)]
            self.assertEqual(qa.run(include_pku=True)["pku"], status)

    def test_fixed_routes_and_separate_gates(self):
        report = self.report(0)
        self.assertEqual(report["live"], dict.fromkeys(
            ("zenodo", "eu", "openaire", "utokyo", "kyoto", "api_kit", "openosf_files"), "passed"))
        self.assertIn("pku", report["gated"])
        self.zenodo.assert_called_once_with("https://zenodo.org/api/records/25233199")
        self.graph.assert_called_once_with("https://api.openaire.eu/graph/v3/research-products/" + qa.GRAPH_ID)
        self.assertEqual(self.index.call_count, 2)
        self.assertEqual(self.kit.call_args.args[0][-4:], ["kit", "fetch", "registration", "h79ws"])
        self.files.assert_called_once_with(api_only=True, max_requests=3, max_retries=0,
                                           timeout=12, trust_env=True)
        self.project.storage.return_value.resolve.assert_called_once_with("OSC2012.pdf")

    def test_independent_hosts_overlap_without_overlapping_sibling_reads(self):
        rendezvous = Barrier(2, timeout=3)
        events = []

        def kit(*args, **kwargs):
            rendezvous.wait()
            events.append("kit")
            return self.kit.return_value

        def work(url):
            if "W7166127860" in url:
                rendezvous.wait()
                events.append("utokyo")
            else:
                self.assertIn("utokyo", events)
            return indexed_work(url)

        self.kit.side_effect = kit
        self.index.side_effect = work
        with patch.object(qa, "file_metadata", side_effect=lambda: "kit" in events):
            results = qa.run()
        self.assertEqual(len(results), 7)
        self.assertEqual(set(results.values()), {"passed"})
        self.assertEqual(self.index.call_count, 2)
        self.zenodo.assert_called_once()

    def test_community_is_independent_and_dois_required(self):
        self.zenodo.return_value["metadata"]["communities"] = []
        self.graph.return_value["pids"] = []
        checks = self.report(1)["live"]
        self.assertEqual(checks["zenodo"], "passed")
        self.assertEqual(checks["eu"], "failed_metadata")
        self.assertEqual(checks["openaire"], "failed_metadata")

    def test_wrong_record_or_wrong_repository_fails(self):
        self.zenodo.return_value["id"] = 1
        self.index.side_effect = lambda url: {**indexed_work(url), "locations": []}
        checks = self.report(1)["live"]
        for provider in ("zenodo", "eu", "utokyo", "kyoto"):
            self.assertEqual(checks[provider], "failed_metadata")

    def test_no_retry_or_response_leak_on_throttle(self):
        self.zenodo.side_effect = qa.zenodo.AdapterError("Zenodo HTTP 429; Retry-After: sensitive")
        self.index.side_effect = qa.institutions.AdapterError("Provider HTTP 429; sensitive")
        checks = self.report(1)["live"]
        self.zenodo.assert_called_once()
        self.index.assert_called_once()
        for provider in ("zenodo", "eu", "utokyo"):
            self.assertEqual(checks[provider], "http_429")
        self.assertEqual(checks["kyoto"], "skipped_upstream")
        self.assertEqual(checks["api_kit"], "passed")

    def test_throttle_deadlines_survive_wrapped_provider_errors_and_hold_only_shared_hosts(self):
        from urllib.error import HTTPError
        def wrapped(cls, seconds):
            try:
                try:
                    raise HTTPError("sensitive", 429, "sensitive", {"Retry-After": seconds}, None)
                except HTTPError:
                    raise cls("Provider HTTP 429; sensitive") from None
            except cls as exc:
                return exc
        self.index.side_effect = wrapped(qa.institutions.AdapterError, "Thu, 01 Jan 2099 00:00:00 GMT")
        self.graph.side_effect = wrapped(qa.openaire.AdapterError, "14400")
        self.zenodo.side_effect = wrapped(qa.zenodo.AdapterError, "7200")
        first = self.report(1)
        deadlines = first["retry_not_before"]
        self.assertEqual(set(deadlines), {"utokyo", "openaire", "zenodo"})
        self.assertEqual(deadlines["utokyo"], "2099-01-01T00:00:00+00:00")
        self.assertEqual(first["live"]["kyoto"], "skipped_upstream")
        self.assertEqual(first["live"]["eu"], "http_429")
        for label, delay in (("openaire", 14400), ("zenodo", 7200)):
            self.assertGreaterEqual((qa.datetime.fromisoformat(deadlines[label]) -
                                     qa.datetime.fromisoformat(first["checked_at"])).total_seconds(), delay - 2)
        held = self.report(1, ["--zenodo-not-before", deadlines["zenodo"],
                               "--openalex-not-before", deadlines["utokyo"],
                               "--openaire-not-before", deadlines["openaire"]])
        for label in ("utokyo", "kyoto", "openaire", "zenodo", "eu"):
            self.assertEqual(held["live"][label], "skipped_cooldown")
            original = {"kyoto": "utokyo", "eu": "zenodo"}.get(label, label)
            self.assertEqual(held["retry_not_before"][label], deadlines[original])
        self.assertEqual(held["live"]["api_kit"], "passed")
        for mock in (self.index, self.graph, self.zenodo):
            mock.assert_called_once()
        self.index.side_effect = indexed_work
        self.graph.side_effect = self.zenodo.side_effect = None
        self.assertEqual(self.report(0, ["--openalex-not-before", "2020-01-01T00:00:00Z"])
                         ["live"]["kyoto"], "passed")

    def test_pku_worker_deadline_is_validated_and_skips_only_the_restricted_citation(self):
        kit = self.kit.return_value
        due = "2099-01-01T00:00:00+00:00"
        self.kit.side_effect = [kit, SimpleNamespace(returncode=1, stdout=("http_429 " + due).encode()),
                                kit, kit, SimpleNamespace(returncode=0, stdout=b"passed"),
                                kit, SimpleNamespace(returncode=1, stdout=b"http_429 sensitive")]
        first = self.report(1, ["--pku"])
        self.assertEqual(first["live"]["pku"], "http_429")
        self.assertEqual(first["retry_not_before"], {"pku": due})
        held = self.report(1, ["--pku", "--pku-not-before", due])
        self.assertEqual(held["live"]["pku"], "skipped_cooldown")
        self.assertEqual(held["retry_not_before"], {"pku": due})
        self.assertEqual(held["live"]["utokyo"], "passed")
        self.assertEqual(self.kit.call_count, 3)
        self.assertEqual(self.report(0, ["--pku"])["live"]["pku"], "passed")
        self.assertEqual(self.report(1, ["--pku"])["live"]["pku"], "failed_adapter")

    def test_kit_deferred_response_is_not_lost_across_process_boundary(self):
        self.kit.return_value = SimpleNamespace(returncode=2,
            stderr=b"OSF rate limit reached. Retry after 14400 seconds.\n")
        first = self.report(1)
        self.assertEqual(first["live"]["api_kit"], "http_429")
        self.assertEqual(first["live"]["openosf_files"], "skipped_upstream")
        deadline = first["retry_not_before"]["api_kit"]
        self.assertGreaterEqual((qa.datetime.fromisoformat(deadline) -
                                 qa.datetime.fromisoformat(first["checked_at"])).total_seconds(), 14398)
        self.assertEqual(self.report(1, ["--osf-not-before", deadline])["live"]["api_kit"], "skipped_cooldown")
        self.kit.assert_called_once()
        self.files.assert_not_called()

    def test_challenge_and_kit_error_stop_sibling_calls(self):
        self.index.side_effect = qa.institutions.AdapterError("Not JSON; possible access challenge")
        self.kit.return_value = SimpleNamespace(returncode=2, stderr=b"OSF rate limit reached. sensitive")
        checks = self.report(1)["live"]
        self.assertEqual(checks["utokyo"], "possible_challenge")
        self.assertEqual(checks["kyoto"], "skipped_upstream")
        self.assertEqual(checks["api_kit"], "http_429")
        self.assertEqual(checks["openosf_files"], "skipped_upstream")
        self.files.assert_not_called()

    def test_file_metadata_throttle_stops_after_kit_and_recovers_next_window(self):
        from openosf.exceptions import RateLimitError

        resolve = self.project.storage.return_value.resolve
        resolve.side_effect = [RateLimitError("sensitive", status=429, retry_after=60), self.item]
        live = self.report(1)["live"]
        self.assertEqual(live["api_kit"], "passed")
        self.assertEqual(live["openosf_files"], "http_429")
        resolve.assert_called_once_with("OSC2012.pdf")
        self.assertEqual(self.files.call_args.kwargs["max_retries"], 0)
        self.assertEqual(self.report(0)["live"]["openosf_files"], "passed")
        self.assertEqual(resolve.call_count, 2)

    def test_long_file_throttle_gates_both_osf_reads_only_until_expiry(self):
        from openosf.exceptions import RateLimitError
        resolve = self.project.storage.return_value.resolve
        resolve.side_effect = [RateLimitError("sensitive", status=429, retry_after=14400), self.item]
        first = self.report(1)
        deadline = first["retry_not_before"]["openosf_files"]
        self.assertGreaterEqual((qa.datetime.fromisoformat(deadline) -
                                 qa.datetime.fromisoformat(first["checked_at"])).total_seconds(), 14398)
        held = self.report(1, ["--osf-not-before", deadline])
        self.assertEqual(held["retry_not_before"], {"api_kit": deadline, "openosf_files": deadline})
        self.assertEqual(held["live"]["api_kit"], "skipped_cooldown")
        self.assertEqual(held["live"]["openosf_files"], "skipped_cooldown")
        self.assertEqual(held["live"]["kyoto"], "passed")
        self.kit.assert_called_once()
        resolve.assert_called_once()
        self.assertEqual(self.report(0, ["--osf-not-before", "2020-01-01T00:00:00Z"])
                         ["live"]["openosf_files"], "passed")

    def test_file_misses_are_content_and_structured_http_status_wins(self):
        from urllib.error import HTTPError
        from openosf.exceptions import RateLimitError
        for exc in [HTTPError("https://example.invalid",429,"sensitive",{},None),
                    RateLimitError("HTTP 404 sensitive", status=429)]:
            with self.subTest(error=type(exc).__name__):
                self.assertEqual(qa.failure(exc), "http_429")
        resolve = self.project.storage.return_value.resolve
        resolve.side_effect = [FileNotFoundError("sensitive"), IsADirectoryError("sensitive"), self.item]
        for i in range(2):
            with self.subTest(attempt=i):
                self.assertEqual(self.report(1)["live"]["openosf_files"], "failed_metadata")
        self.assertEqual(self.report(0)["live"]["openosf_files"], "passed")

    def test_wrong_file_or_withdrawn_registration_is_not_a_pass(self):
        self.item.id = "0" * 24
        self.kit.return_value.stdout = self.kit.return_value.stdout.replace("false", "true")
        checks = self.report(1)["live"]
        self.assertEqual(checks["api_kit"], "failed_metadata")
        self.assertEqual(checks["openosf_files"], "failed_metadata")

    def test_nonpublic_parent_stops_before_listing(self):
        self.project.attributes = {"public": False}
        self.assertEqual(self.report(1)["live"]["openosf_files"], "failed_metadata")
        self.project.storage.assert_not_called()

    def test_timeout_and_unknown_error_stay_redacted(self):
        self.graph.side_effect = TimeoutError("sensitive")
        self.kit.side_effect = RuntimeError("sensitive")
        checks = self.report(1)["live"]
        self.assertEqual(checks["openaire"], "unavailable")
        self.assertEqual(checks["api_kit"], "failed_adapter")


class PackagedProviderGate(unittest.TestCase):
    def test_exact_archive_runs_once_and_preserves_maintainer_provider(self):
        import tempfile
        import sys
        builder_spec = importlib.util.spec_from_file_location(
            "builder", qa.ROOT / "scripts/build_international_beta.py")
        builder = importlib.util.module_from_spec(builder_spec)
        builder_spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as folder:
            archive = builder.archive(Path(folder) / "candidate.zip", "a" * 40)
            old_module = qa.institutions
            old_zenodo = qa.zenodo
            def inspect(*, include_pku):
                self.assertTrue(include_pku)
                self.assertIsNot(qa.zenodo, old_zenodo)
                self.assertIsNot(qa.institutions, old_module)
                self.assertIs(sys.modules["zenodo"], qa.zenodo)
                with self.assertRaisesRegex(ValueError, "disabled"):
                    qa.institutions.fetch("pku", "doi:10.18170/DVN/TEST", transport=lambda _: self.fail("network"))
                return {"utokyo":"passed", "kyoto":"passed"}
            with patch.object(qa, "run", side_effect=inspect) as runner:
                self.assertEqual(qa.run_packaged(archive, "a"*40, include_pku=True)["kyoto"], "passed")
                runner.assert_called_once_with(include_pku=True)
            self.assertIs(qa.institutions, old_module)
            self.assertIs(qa.zenodo, old_zenodo)
            with patch.object(qa, "run") as runner:
                with self.assertRaises(ValueError):
                    qa.run_packaged(archive, "b"*40)
                archive.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    qa.run_packaged(archive, "a"*40)
                runner.assert_not_called()
