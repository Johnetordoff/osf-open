"""Offline tests for the deposit adapters, state contract, language files and offline sheet."""
import html.parser
import io
import json
import os
import re
import socket
import stat
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

import fake_providers as fake
import trial
from deposit import cli, destinations, handoff, messages
from deposit import packet as pk
from deposit.adapters import ADAPTERS
from deposit.session import Receipt, Session, compare, reference
from deposit.transport import DepositError, Rejected, Secret, Transport, Uncertain, Unavailable

HERE = Path(__file__).resolve().parent
REAL_LOOKUP = socket.getaddrinfo


def loopback_only(host, *args, **kwargs):
    if host != "127.0.0.1":
        raise AssertionError("No network: " + str(host))
    return REAL_LOOKUP(host, *args, **kwargs)


# One surveyed destination per platform. The tests always use the platform's test host or a stand-in.
CASES = {"dataverse": (fake.FakeDataverse, {"collection": "sandbox"}, "review"),
         "inveniordm": (fake.FakeInvenio, {"publisher": "Example Repository", "community": "c-1"}, "publish"),
         "figshare": (fake.FakeFigshare, {"categories": [12]}, "publish"),
         "dryad": (fake.FakeDryad, {"field_of_science": "Biological sciences", "funders": ["Example Fund"]}, "review")}


def example(platform, **changes):
    dest = next(d for _, d in destinations.search(kind="api") if d["adapter"] == platform)
    packet = {"format": pk.FORMAT, "destination": dest["id"], "title": "Synthetic étude \"A\" 研究",
              "creators": [{"family": "García", "given": "Ana", "orcid": "0000-0002-1825-0097", "affiliation": "Example Lab",
                            "email": "ana@example.org"}, {"family": "Ōkubo", "given": "Rei", "orcid": "0000-0001-5109-3700",
                                                          "affiliation": "Example Lab", "email": "rei@example.org"}],
              "description": "Synthetic test only.", "kind": "dataset", "keywords": ["one", "two", "three"],
              "subjects": ["Other"], "license": "CC0-1.0" if platform == "dryad" else "CC-BY-4.0", "visibility": "public",
              "publication_date": "2026-12-24", "contact": {"name": "Ana García", "email": "ana@example.org"},
              "options": CASES[platform][1], "confirm": {name: True for name in pk.CONFIRM}, **changes}
    return dest, packet


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.enterContext(patch("socket.getaddrinfo", side_effect=loopback_only))
        self.paths = [self.dir / "data one.csv", self.dir / "Ünï.bin"]
        self.paths[0].write_bytes(b"a,b\r\n1,2\r\n")
        self.paths[1].write_bytes(bytes(range(256)) * 6000)  # Two Figshare parts, with every byte value.

    def session(self, platform, **changes):
        maker, options, action = CASES[platform]
        provider = maker(self)
        dest, packet = example(platform, **changes)
        origin = "https://" + provider.host
        adapter = ADAPTERS[platform](origin, Secret(fake.TOKEN), packet["options"], provider.opener)
        receipt = Receipt(self.dir / "receipt.json")
        self.enterContext(receipt)
        return provider, Session(receipt, dest, origin, packet, pk.scan(self.paths), adapter), action


class Roundtrip(Base):
    def test_draft_is_private_verified_and_submitted_once(self):
        for platform in CASES:
            with self.subTest(platform), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                provider, session, action = self.session(platform)
                self.assertEqual(cli.issues(session.packet, session.destination, session.files), [])
                data = session.draft(session.draft_code())
                self.assertEqual(data["state"], "draft_verified", data)
                checks = {(c["field"], c.get("name")): c["result"] for c in data["checks"]}
                self.assertEqual(checks["title", None], "match")
                self.assertEqual(checks["creators", None], "match")
                self.assertEqual(checks["license", None], "match")
                for path in self.paths:
                    # Dryad reports no checksum before submission. That must stay visible.
                    self.assertEqual(checks["file", path.name], "not_reported" if platform == "dryad" else "match")
                self.assertFalse([w for w in provider.writes() if re.search("publish|submit|review", w[1]) or w[0] == "PATCH"])
                before = len(provider.writes())
                data = session.submit(action, session.submit_code(action))
                self.assertEqual(data["state"], "submitted")
                self.assertEqual(len(provider.writes()), before + 1)
                self.assertEqual(data["provider_state"], "published" if platform == "inveniordm" else "in_review")
                for again in (lambda: session.submit(action, "x"), lambda: session.draft(session.draft_code()), session.resume):
                    with self.assertRaises(Rejected):
                        again()
                self.assertEqual(session.verify()["state"], "submitted")
                self.assertEqual(len(provider.writes()), before + 1)

    def test_every_call_goes_to_the_chosen_host_with_the_token_in_one_header(self):
        for platform in CASES:
            with self.subTest(platform), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                provider, session, _ = self.session(platform)
                session.draft(session.draft_code())
                for method, host, path, headers, body in provider.requests:
                    self.assertIn(host, (provider.host, "fup-eu-west-1.figshare.com"))
                    self.assertNotIn(fake.TOKEN, path)
                    self.assertNotIn(fake.TOKEN.encode(), body)
                    carrying = [k for k, v in headers.items() if fake.TOKEN in v]
                    self.assertEqual(len(carrying), 1 if host == provider.host else 0)

    def test_embargo(self):
        for platform in ("dataverse", "inveniordm", "figshare"):
            with self.subTest(platform), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                _, session, _ = self.session(platform, visibility="embargoed", embargo_until="2099-01-01", embargo_reason="Review")
                data = session.draft(session.draft_code())
                self.assertEqual(data["state"], "draft_verified", data["checks"])
                self.assertIn({"field": "embargo_until", "result": "match"}, data["checks"])

    def test_restricted_files(self):
        for platform in ("dataverse", "inveniordm"):
            with self.subTest(platform), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                _, session, _ = self.session(platform, visibility="restricted")
                self.assertEqual(session.draft(session.draft_code())["state"], "draft_verified")

    def test_invenio_community_review(self):
        provider, session, _ = self.session("inveniordm")
        session.draft(session.draft_code())
        data = session.submit("review", session.submit_code("review"))
        self.assertEqual(data["provider_state"], "in_review")
        record, = provider.records.values()
        self.assertEqual(record["review"]["receiver"], {"community": "c-1"})


class TestSiteTrial(Base):
    def test_trial_interrupts_resumes_and_never_submits(self):
        for site, maker in (("dataverse", fake.FakeDataverse), ("zenodo", fake.FakeInvenio), ("dryad", fake.FakeDryad)):
            with self.subTest(site):
                provider, lines = maker(self), []
                self.assertTrue(trial.run(site, Secret(fake.TOKEN), "sandbox", provider.opener, lines.append), lines)
                text = "\n".join(lines)
                self.assertIn("needs_reconciliation", text)
                self.assertNotIn(fake.TOKEN, text)
                self.assertEqual(len(provider.records), 1)
                # Dryad's two files have no checksum to match, and the report must say so.
                self.assertEqual(text.count(": match"), 4 if site == "dryad" else 6, text)
                self.assertEqual("reported no checksum" in text, site == "dryad")
                self.assertFalse([w for w in provider.writes() if re.search("publish|submit|review", w[1])])
                self.assertEqual({r[1] for r in provider.requests}, {provider.host})
                self.assertIn(provider.host, ("demo.dataverse.org", "sandbox.zenodo.org", "sandbox.datadryad.org"))

    def test_trial_creates_nothing_with_a_bad_token_or_collection(self):
        for token, collection in (("synthetic-token-0002", "sandbox"), (fake.TOKEN, "missing"), (fake.TOKEN, "../x")):
            provider = fake.FakeDataverse(self)
            with self.assertRaises(DepositError):
                trial.run("dataverse", Secret(token), collection, provider.opener, lambda _: None)
            self.assertEqual(provider.writes(), [])

    def test_dryad_trial_fails_when_a_file_or_field_differs(self):
        def longer(record):
            record["files"]["trial-notes.txt"] += b"x"
        for change in (longer, lambda record: record.update(title="Other"), lambda record: record.update(license=None)):
            provider, lines, reads = fake.FakeDryad(self), [], []
            view = provider.view

            def changed(ident):
                if len(provider.records[ident]["files"]) == 2 and not reads:
                    reads.append(change(provider.records[ident]))
                return view(ident)
            provider.view = changed
            self.assertFalse(trial.run("dryad", Secret(fake.TOKEN), None, provider.opener, lines.append), lines)
            self.assertTrue(reads)


class Failures(Base):
    def test_no_write_without_the_exact_approval(self):
        provider, session, _ = self.session("dataverse")
        for value in ("", None, "0000-0000-0000", session.draft_code() + " "):
            with self.assertRaises(Rejected):
                session.draft(value)
        self.assertEqual(provider.requests, [])
        old = session.draft_code()
        session.packet["title"] += "."
        with self.assertRaises(Rejected):
            session.draft(old)
        self.assertEqual(provider.requests, [])

    def test_lost_create_reply_never_makes_a_second_draft(self):
        for platform in ("dataverse", "inveniordm", "figshare"):
            with self.subTest(platform), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                provider, session, _ = self.session(platform)
                provider.faults["POST", 1] = "drop_after"
                with self.assertRaises(Uncertain):
                    session.draft(session.draft_code())
                self.assertEqual(session.receipt.data["state"], "needs_reconciliation")
                with self.assertRaises(Rejected):
                    session.draft(session.draft_code())
                with self.assertRaises(Rejected):
                    session.resume()
                found = session.reconcile()
                self.assertEqual(len(found), 1)
                data = session.resume(found[0])
                self.assertEqual(data["state"], "draft_verified", data)
                self.assertEqual(len(provider.records), 1)

    def test_server_error_on_a_write_is_uncertain_and_a_refusal_is_not(self):
        for status, error, state in ((500, Uncertain, "needs_reconciliation"), (503, Uncertain, "needs_reconciliation"),
                                     (408, Uncertain, "needs_reconciliation"), (400, Rejected, "local_review"),
                                     (403, Rejected, "local_review"), (302, Rejected, "local_review"), (429, Rejected, "local_review")):
            with self.subTest(status), tempfile.TemporaryDirectory() as folder:
                self.dir = Path(folder)
                provider, session, _ = self.session("dataverse")
                provider.faults["POST", 1] = (status, {"Retry-After": "120", "Location": "https://example.org/"})
                with self.assertRaises(error) as caught:
                    session.draft(session.draft_code())
                self.assertEqual(session.receipt.data["state"], state)
                self.assertEqual(len(provider.writes()), 1)
                if status == 429:
                    self.assertEqual(caught.exception.params["seconds"], "120")

    def test_lost_upload_reply_resumes_without_a_duplicate_file(self):
        provider, session, _ = self.session("dataverse")
        provider.faults["POST", 2] = "drop_after"
        with self.assertRaises(Uncertain):
            session.draft(session.draft_code())
        self.assertEqual(session.resume()["state"], "draft_verified")
        self.assertEqual([f["label"] for f in provider.records[100]["files"]], [p.name for p in self.paths])

    def test_lost_submit_reply_is_settled_by_reading(self):
        provider, session, _ = self.session("dataverse")
        session.draft(session.draft_code())
        provider.faults["POST", 4] = "drop_after"
        with self.assertRaises(Uncertain):
            session.submit("review", session.submit_code("review"))
        self.assertEqual(session.receipt.data["state"], "needs_reconciliation")
        with self.assertRaises(Rejected):
            session.submit("review", "x")
        self.assertEqual(session.status()["provider_state"], "in_review")
        self.assertEqual(len(provider.writes()), 4)

    def test_submit_that_never_arrived_needs_a_new_code(self):
        provider, session, _ = self.session("dataverse")
        session.draft(session.draft_code())
        old = session.submit_code("review")
        provider.faults["POST", 4] = "drop_before"
        with self.assertRaises(Uncertain):
            session.submit("review", old)
        self.assertEqual(session.status()["state"], "draft_verified")
        self.assertNotEqual(session.submit_code("review"), old)
        with self.assertRaises(Rejected):
            session.submit("review", old)

    def test_changed_remote_draft_blocks_submission(self):
        provider, session, _ = self.session("dataverse")
        session.draft(session.draft_code())
        value = session.submit_code("review")
        provider.records[100]["files"][0]["dataFile"]["checksum"]["value"] = "0" * 32
        with self.assertRaises(Rejected):
            session.submit("review", value)
        self.assertEqual(session.receipt.data["state"], "draft_mismatch")
        self.assertEqual(provider.records[100]["locks"], [])

    def test_file_changed_after_the_scan(self):
        provider, session, _ = self.session("inveniordm")
        self.paths[1].write_bytes(b"short")
        with self.assertRaises(Uncertain):
            session.draft(session.draft_code())
        self.assertEqual(session.receipt.data["error"], "file_changed")
        self.paths[1].write_bytes(b"\0" * 256 * 6000)
        with self.assertRaises(DepositError):
            session.resume()
        self.assertNotEqual(session.receipt.data["state"], "draft_verified")

    def test_same_size_replacement_is_caught_by_checksum(self):
        _, session, _ = self.session("dataverse")
        self.paths[1].write_bytes(b"\1" * 256 * 6000)
        with self.assertRaises(Uncertain):
            session.draft(session.draft_code())
        self.assertEqual(session.receipt.data["state"], "draft_mismatch")
        with self.assertRaises(Rejected):
            session.submit_code("publish")

    def test_dryad_file_without_a_checksum_is_not_trusted_on_resume(self):
        provider, session, _ = self.session("dryad")
        provider.faults["PUT", 2] = "drop_after"
        with self.assertRaises(Uncertain):
            session.draft(session.draft_code())
        with self.assertRaises(Rejected) as caught:
            session.resume()
        self.assertEqual(caught.exception.key, "draft_files_differ")
        self.assertEqual(len(provider.writes()), 3)

    def test_resume_refuses_an_unrelated_draft(self):
        provider, session, _ = self.session("dataverse")
        provider.faults["POST", 1] = "drop_before"
        with self.assertRaises(Uncertain):
            session.draft(session.draft_code())
        _, other = example("dataverse", title="Someone else’s work")
        provider.records[555] = {**ADAPTERS["dataverse"].payload(other, other["options"])["datasetVersion"], "id": 555,
                                 "license": {}, "versionState": "DRAFT", "files": [], "locks": [],
                                 "datasetPersistentId": "doi:10.5072/FK2/X"}
        with self.assertRaises(Rejected):
            session.resume("555")
        with self.assertRaises(Rejected):
            session.resume("../1")
        self.assertEqual(len(provider.writes()), 1)

    def test_receipt_is_private_locked_and_bound(self):
        provider, session, _ = self.session("dataverse")
        session.draft(session.draft_code())
        path = session.receipt.path
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        text = path.read_text()
        for private in (fake.TOKEN, "étude", "Synthetic test only", "García", "ana@example.org", str(self.dir)):
            self.assertNotIn(private, text)
        with self.assertRaises(Rejected), Receipt(path):
            pass
        session.packet["description"] = "Changed"
        with self.assertRaises(Rejected):
            session.verify()

    def test_license_missing_at_the_provider(self):
        provider, session, _ = self.session("dataverse", license="CC-BY-NC-4.0")
        with self.assertRaises(Rejected):
            session.draft(session.draft_code())
        self.assertEqual(provider.writes(), [])


class TransportRules(Base):
    def test_addresses(self):
        for bad in ("http://example.org", "https://example.org/", "https://user@example.org", "https://example.org:444",
                    "https://localhost", "https://127.0.0.1", "https://EXAMPLE.org", "https://example.org\n"):
            with self.subTest(bad), self.assertRaises(Rejected):
                Transport(bad, Secret(fake.TOKEN), ADAPTERS["dryad"].auth)
        link = Transport("https://api.figshare.com", Secret(fake.TOKEN), ADAPTERS["figshare"].auth, "figshare.com")
        for url in ("https://evilfigshare.com/x", "https://figshare.com.evil.org/x", "http://a.figshare.com/x",
                    "https://a.figshare.com@evil.org/x", "https://a.figshare.com/../x", "https://a.figshare.com/x#y"):
            with self.subTest(url), self.assertRaises(Rejected):
                link.send("PUT", url, b"x")

    def test_secret_never_prints(self):
        secret = Secret(fake.TOKEN)
        self.assertNotIn(fake.TOKEN, repr(secret) + str(secret) + f"{secret}" + repr([secret]))
        with self.assertRaises(TypeError):
            __import__("pickle").dumps(secret)
        for bad in ("", "short", "has space in it", "line\nbreak1", "ключ-доступа"):
            with self.assertRaises(Rejected):
                Secret(bad)

    def test_reads_fail_as_unavailable_and_replies_are_bounded(self):
        provider, session, _ = self.session("dryad")
        with patch("deposit.transport.MAX_REPLY", 4), self.assertRaises(Unavailable):
            session.adapter.http.get("/api/v2/test")


class Packets(Base):
    def test_example_is_complete_and_each_gap_is_named(self):
        for platform in CASES:
            dest, packet = example(platform)
            self.assertEqual(cli.issues(packet, dest, []), [])
            for key in ("title", "description", "kind", "license", "visibility", "creators"):
                found = pk.problems({k: v for k, v in packet.items() if k != key})
                self.assertIn(("missing", key), found)

    def test_confirmations_must_be_true_booleans(self):
        _, packet = example("dryad")
        for name in pk.CONFIRM:
            for value in (False, None):
                rows = pk.problems({**packet, "confirm": {**packet["confirm"], name: value}})
                self.assertTrue(rows)
        self.assertIn(("invalid", "confirm"), pk.problems({**packet, "confirm": {"rights": "yes"}}))
        self.assertEqual(len([r for r in pk.problems({**packet, "confirm": {}}) if r[0].startswith("confirm_")]), 5)

    def test_values(self):
        _, packet = example("dataverse")
        for change, code in (({"license": "WTFPL"}, "license_unknown"), ({"related": ["https://doi.org/10.1/x"]}, "related_doi"),
                             ({"creators": [{"family": "X", "orcid": "0000-0002-1825-0098"}]}, "orcid"),
                             ({"visibility": "embargoed", "embargo_until": "2020-01-01"}, "embargo_date"),
                             ({"visibility": "embargoed", "embargo_until": "2026-02-30"}, "embargo_date"),
                             ({"embargo_until": "2099-01-01"}, "embargo_unused"), ({"title": "a\x00b"}, "invalid"),
                             ({"options": {"collection": "../admin"}}, None), ({"options": {"url": "x"}}, "invalid"),
                             ({"kind": "movie"}, "invalid"), ({"creators": "Ana"}, "invalid")):
            with self.subTest(change):
                rows = pk.problems({**packet, **change}, date(2026, 12, 24))
                self.assertEqual([c for c, _ in rows][:1], [code] if code else [])
        # A collection name is always one escaped path segment.
        adapter = ADAPTERS["dataverse"]("https://demo.dataverse.org", Secret(fake.TOKEN), {"collection": "../admin"})
        with patch.object(adapter.http, "send", side_effect=Rejected("stop")) as send, self.assertRaises(Rejected):
            adapter._license = {}
            adapter.create(packet)
        self.assertEqual(send.call_args.args[1], "/api/dataverses/..%2Fadmin/datasets")

    def test_untrusted_files(self):
        for raw in (b"", b"[]", b"{", b'{"format":"other"}', b'\xff', b'{"format":"osf-publisher/packet-v1","token":"x"}',
                    b'{"format":"osf-publisher/packet-v1","title":"a","title":"b"}', b"[" * 100000, b" " * (pk.MAX_PACKET + 1)):
            with self.subTest(raw[:30]), self.assertRaises(Rejected):
                pk.load(raw)

    def test_scan_refuses_links_folders_secrets_and_duplicates(self):
        (self.dir / ".env").write_text("x")
        (self.dir / "empty").write_text("")
        (self.dir / "link.csv").symlink_to(self.paths[0])
        os.mkfifo(self.dir / "pipe")
        (self.dir / "sub").mkdir()
        (self.dir / "sub" / "DATA ONE.csv").write_text("x")
        for bad in ([self.dir / ".env"], [self.dir / "empty"], [self.dir / "link.csv"], [self.dir / "pipe"], [self.dir / "sub"],
                    [self.dir / "none"], [self.paths[0], self.dir / "sub" / "DATA ONE.csv"], [self.paths[0]] * 101):
            with self.subTest(str(bad[0])), self.assertRaises(Rejected):
                pk.scan(bad)

    def test_platform_rules(self):
        def codes(platform, files=(), **changes):
            dest, packet = example(platform, **changes)
            return {c for c, _ in cli.issues(packet, dest, list(files))}
        self.assertEqual(codes("dryad", license="CC-BY-4.0", kind="software", keywords=["a"], visibility="restricted"),
                         {"dryad_license", "dryad_kind", "dryad_keywords", "dryad_visibility"})
        self.assertEqual(codes("figshare", visibility="restricted"), {"restricted_unsupported"})
        self.assertEqual(codes("dataverse", [{"name": "a.zip"}, {"name": "a:b"}], subjects=["Magic"]),
                         {"dataverse_archive", "file_characters", "dataverse_subject"})

    def test_unknown_is_never_reported_as_a_match(self):
        _, packet = example("dataverse")
        files = pk.manifest(pk.scan(self.paths))
        seen = dict(title=None, creators=None, license=None, visibility=None, embargo_until=None,
                    files=[{"name": f["name"], "size": None} for f in files])
        self.assertEqual({r["result"] for r in compare(packet, files, seen)}, {"not_reported"})
        seen["files"].append({"name": "extra.txt", "size": 1})
        self.assertIn("unexpected", {r["result"] for r in compare(packet, files, seen)})


class Directory(unittest.TestCase):
    def test_all_187_campuses_match_the_shared_directory(self):
        shared = json.loads((HERE.parent / "study-ledger/review/institutions.json").read_text(encoding="utf-8"))
        rows = destinations.campuses()
        self.assertEqual([(c["id"], c["name"]) for c in rows], [(c["id"], c["name"]) for c in shared])
        for ours, theirs in zip(rows, shared):
            mine = {d["id"]: d["url"] for d in ours["destinations"]}
            for repo in theirs["repositories"]:
                self.assertEqual(mine.get(repo["id"]), repo["url"], repo["id"])

    def test_every_class_has_the_evidence_it_claims(self):
        import hashlib
        proof = json.loads((HERE / "r1/evidence.json").read_text(encoding="utf-8"))["campuses"]
        found = {d["id"]: d for c in proof for d in c["destinations"]}
        self.assertEqual(set(found), set(destinations._index()))
        for ident, (campus, dest) in destinations._index().items():
            with self.subTest(ident):
                self.assertEqual(ident, campus["id"] + "-" + hashlib.sha256(dest["url"].encode()).hexdigest()[:12])
                self.assertIn(dest["class"], destinations.CLASSES)
                self.assertEqual(dest["class"], found[ident]["class"])
                read = [e for e in found[ident]["evidence"] if e["read"]]
                if dest["class"] != "unverified":
                    self.assertTrue(read)
                for url in (dest["url"], dest.get("guide"), *(e["url"] for e in found[ident]["evidence"])):
                    self.assertRegex(url or "https://a.org/", r"^https://[A-Za-z0-9.-]+(?:[/?#][^\s<>\"]*)?$")
                for e in found[ident]["evidence"]:
                    date.fromisoformat(e["date"])
                    self.assertNotRegex(e["finding"], r"[\w.]+@[\w.]+\.\w+")
                if dest["class"] == "api":
                    self.assertIs(dest["self_deposit"], True)
                    self.assertIn(found[ident]["basis"], ("institution", "host", "platform"))
                    if dest["adapter"]:
                        self.assertIn(dest["adapter"], ADAPTERS)
                        self.assertRegex(dest["api"]["origin"], r"^https://[a-z0-9.-]+$")
                else:
                    self.assertIsNone(dest["adapter"])

    def test_live_sites_stay_closed_until_qualified(self):
        self.assertEqual(destinations.qualified(), {})
        for _, dest in destinations.search():
            with self.assertRaises(Rejected):
                destinations.target(dest)
            if dest.get("adapter") in destinations.SANDBOX:
                self.assertEqual(destinations.target(dest, True), destinations.SANDBOX[dest["adapter"]])
            else:
                with self.assertRaises(Rejected):
                    destinations.target(dest, True)

    def test_search_ignores_accents_and_case(self):
        self.assertTrue(destinations.search("YALÉ dataverse", "api"))
        self.assertEqual(destinations.search("no such campus"), [])


class Languages(Base):
    def test_all_six_un_languages_are_complete(self):
        data = messages.catalog()
        self.assertEqual(sorted(data["languages"]), ["ar", "en", "es", "fr", "ru", "zh-hans"])
        for key, row in data["text"].items():
            self.assertEqual(len(row), 6, key)
            self.assertTrue(all(v.strip() for v in row), key)
            slots = [set(re.findall(r"\{(\w+)\}", v)) for v in row]
            self.assertTrue(all(s == slots[0] for s in slots), key)
        self.assertEqual(set(handoff.FOOTER), set(data["languages"]))

    def test_every_message_key_in_the_code_exists(self):
        text = messages.catalog()["text"]
        code = "\n".join(p.read_text(encoding="utf-8") for p in (HERE / "deposit").glob("*.py"))
        keys = set(re.findall(r'(?:Rejected|Uncertain|Unavailable|failed)\(\s*"(\w+)"', code))
        keys |= set(re.findall(r'(?:say\(lang, |\bt\()"(\w+)"[,)]', code)) | set(re.findall(r'(?:bad|append)\(\(?"(\w+)", ', code))
        keys |= {"confirm_" + n for n in pk.CONFIRM} | {"class_" + n for n in destinations.CLASSES}
        keys |= {"f_" + n for n in (*handoff.SHOWN, "size")} | {"plan_review", "plan_publish"}
        self.assertGreater(len(keys), 70)
        self.assertEqual({k for k in keys if k not in text}, set())

    def test_language_choice(self):
        with patch.dict(os.environ, {"LANG": "ar_EG.UTF-8"}, clear=True):
            self.assertEqual(messages.pick(), "ar")
            self.assertEqual(messages.pick("zh-CN"), "zh-hans")
            self.assertEqual(messages.pick("de"), "en")

    def test_offline_sheet(self):
        class Page(html.parser.HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags, self.open = [], []

            def handle_starttag(self, tag, attrs):
                self.tags.append((tag, dict(attrs)))
                if tag not in ("meta", "br"):
                    self.open.append(tag)

            def handle_endtag(self, tag):
                assert self.open.pop() == tag, tag
        for kind in destinations.CLASSES:
            campus, dest = destinations.search(kind=kind)[0]
            _, packet = example("dataverse", title="<script>alert(1)</script>", destination=dest["id"])
            for lang in messages.catalog()["languages"]:
                with self.subTest((kind, lang)):
                    folder = handoff.write(self.dir / f"{kind}-{lang}", campus, dest, packet, pk.scan(self.paths), [("missing", "x")], lang)
                    text = (folder / "deposit.html").read_text(encoding="utf-8")
                    page = Page()
                    page.feed(text)
                    self.assertEqual(page.open, [])
                    top = dict(page.tags)["html"]
                    self.assertEqual((top["lang"], top["dir"]), (lang, "rtl" if lang == "ar" else "ltr"))
                    self.assertFalse({"script", "form", "img", "link", "iframe"} & {t for t, _ in page.tags})
                    self.assertIn("&lt;script&gt;", text)
                    self.assertIn("default-src 'none'", text)
                    self.assertIn("width=device-width", text)
                    for f in pk.scan(self.paths):
                        self.assertIn(f"{f['sha256']}  {f['name']}\n", (folder / "SHA256SUMS").read_text(encoding="utf-8"))
        with self.assertRaises(Rejected):
            handoff.write(self.dir, campus, dest, packet, [], [], "en")


class CommandLine(Base):
    def call(self, *argv, answers=(), opener=None, token=fake.TOKEN):
        out, err, replies = io.StringIO(), io.StringIO(), iter(answers)
        self.asked = []

        def ask(prompt):
            self.asked.append(prompt)
            return next(replies)
        real = cli.run
        with patch.dict(os.environ, {cli.TOKEN: token} if token else {}), redirect_stdout(out), redirect_stderr(err), \
                patch.object(cli, "run", lambda a, lang, show: real(a, lang, show, ask if answers else input, opener)):
            code = cli.main(["--lang", "en", *map(str, argv)])
        return code, out.getvalue() + err.getvalue()

    def packet(self, platform, **changes):
        path = self.dir / "packet.json"
        path.write_text(json.dumps(example(platform, **changes)[1], ensure_ascii=False), encoding="utf-8")
        return path

    def files(self):
        return [x for p in self.paths for x in ("--file", p)]

    def test_full_sandbox_walkthrough(self):
        provider = fake.FakeDataverse(self)
        base = (self.packet("dataverse"), *self.files(), "--receipt", self.dir / "r.json", "--sandbox")
        code, text = self.call("draft", *base)
        self.assertEqual(code, 0)
        self.assertEqual(provider.requests, [])
        approval = re.search(r"--approve (\S+)", text)[1]
        code, text = self.call("draft", *base, "--approve", approval, opener=provider.opener)
        self.assertEqual(code, 0, text)
        self.assertIn("matches your details", text)
        code, text = self.call("submit", *base, "--action", "review", answers=[""], opener=provider.opener)
        self.assertIn("Nothing was sent", text)
        self.assertEqual(provider.records[100]["locks"], [])
        approval = re.search(r"Type (\S+)", self.asked[0])[1]
        code, text = self.call("submit", *base, "--action", "review", answers=[approval], opener=provider.opener)
        self.assertEqual(code, 0, text)
        self.assertIn("not public yet", text)
        code, text = self.call("ledger", self.dir / "r.json", "--out", self.dir / "ledger.json")
        self.assertEqual(code, 0, text)
        saved = json.loads((self.dir / "ledger.json").read_text())
        self.assertEqual((saved["status"], saved["doi"], saved["url"]), ("in_review", None, None))

    def test_submission_cannot_be_approved_by_a_program(self):
        provider = fake.FakeDataverse(self)
        base = (self.packet("dataverse"), *self.files(), "--receipt", self.dir / "r.json", "--sandbox")
        approval = re.search(r"--approve (\S+)", self.call("draft", *base)[1])[1]
        self.call("draft", *base, "--approve", approval, opener=provider.opener)
        with patch("sys.stdin", io.StringIO(approval + "\n")):
            code, text = self.call("submit", *base, "--action", "publish", opener=provider.opener)
        self.assertEqual(code, 2)
        self.assertIn("a person at a terminal", text)
        self.assertEqual(provider.records[100]["versionState"], "DRAFT")

    def test_live_draft_is_refused_before_any_token_or_request(self):
        for platform in CASES:
            code, text = self.call("draft", self.packet(platform), *self.files(), "--receipt", self.dir / "r.json", token=None)
            self.assertEqual(code, 2)
            self.assertIn("switched off", text)

    def test_study_ledger_draft_becomes_a_packet_without_guesses(self):
        dest, _ = example("dataverse")
        draft = {"format": "study-ledger/submission-draft-v1", "status": "local_draft", "institution": {}, "destination": dest,
                 "metadata": {"title": "T", "creators": "García, Ana; Rei Ōkubo", "kind": "dataset", "license": "CC-BY-4.0",
                              "access": "public", "note": "N", "files": ""}}
        (self.dir / "draft.json").write_text(json.dumps(draft))
        code, text = self.call("new", self.dir / "draft.json", "--out", self.dir / "p.json")
        self.assertEqual(code, 0, text)
        packet = pk.load((self.dir / "p.json").read_bytes())
        self.assertEqual(packet["creators"], [{"family": "García", "given": "Ana"}, {"family": "Rei Ōkubo"}])
        self.assertEqual(packet["visibility"], "")
        self.assertFalse(any(packet["confirm"].values()))
        code, text = self.call("check", self.dir / "p.json")
        self.assertEqual(code, 1)
        self.assertIn("Confirm that you hold the rights", text)
        (self.dir / "draft.json").write_text('{"format":"x"}')
        self.assertEqual(self.call("new", self.dir / "draft.json", "--out", self.dir / "q.json")[0], 2)

    def test_blank_packets_and_sheets_for_every_destination(self):
        for _, dest in destinations.search():
            packet = cli.template(dest)
            self.assertEqual(set(packet) - pk.FIELDS, set())
            self.assertTrue(pk.problems(packet))
        code, text = self.call("find", "yale", "--class", "api")
        self.assertIn("Yale Dataverse", text)
        manual = destinations.search(kind="manual")[0][1]["id"]
        code, text = self.call("sheet", self.packet("dataverse", destination=manual), *self.files(), "--out", self.dir / "sheet")
        self.assertEqual(code, 0, text)
        self.assertTrue((self.dir / "sheet/deposit.html").exists())

    def test_public_reference_has_no_private_details(self):
        row = {"state": "submitted", "destination": "034-cc9835b1f040", "provider_state": "in_review", "url": "https://x.org/private",
               "public_url": None, "doi": "10.1/x", "files": [{"name": "secret.csv"}], "checked": "2026-12-24T00:00:00Z"}
        self.assertEqual(reference(row), {"format": "study-ledger/deposit-v1", "gateway": "034-cc9835b1f040",
                                          "status": "in_review", "checked": "2026-12-24", "doi": None, "url": None})
        with self.assertRaises(Rejected):
            reference({"state": "draft_verified"})


if __name__ == "__main__":
    unittest.main()
