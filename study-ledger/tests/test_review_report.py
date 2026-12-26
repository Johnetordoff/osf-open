"""The Python report of Study Ledger Review, and that the browser's JavaScript gives the same one. No network."""
import io
import json
import os
import re
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main, skipUnless
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "review"), str(ROOT)]
import osf_api  # noqa: E402
import records  # noqa: E402
import report  # noqa: E402
import review  # noqa: E402

ZENODO, HARVARD, PAPER = "10.5281/zenodo.10916799", "10.7910/DVN/RV80FW", "10.31235/osf.io/kqxy8_v1"
OSF, DATACITE = "https://api.osf.io/v2/", "https://api.datacite.org/dois/"
PAIR = {"registration": "h79ws", "preprint": "kqxy8_v1"}


def osf(kind, rid, **attributes):
    return {"data": {"type": kind, "id": rid, "links": {"html": f"https://osf.io/{rid}/"},
                     "attributes": {"public": True, "title": f"Title of {rid} & <friends>", **attributes}}}


# Made-up replies in the form that each source uses. A number is an HTTP status.
REPLIES = {
    OSF + "registrations/h79ws/": osf("registrations", "h79ws", date_registered="2025-01-01T09:00:00", registration_responses={
        "q1": "Primary outcome: Reading at 4 weeks. Sample size: 120 participants.", "q2": "Analysis plan: linear regression."}),
    OSF + "preprints/kqxy8_v1/": osf("preprints", "kqxy8_v1", date_published="2025-01-19", prereg_links=["https://osf.io/h79ws"],
                                     description="Primary outcome: Mood. We enrolled 105 participants and used logistic regression."),
    OSF + "preprints/abcde_v2/": osf("preprints", "abcde_v2", date_published="2024-05-01", prereg_links=["https://example.org/x"]),
    "https://zenodo.org/api/records/10916799": {"id": 10916799, "status": "published", "doi": ZENODO, "metadata": {
        "title": "Matplotlib: <b>Visualization</b>", "version": "v3.8.4",
        "related_identifiers": [{"identifier": "https://osf.io/h79ws/"}, {"identifier": "https://evil.example/"}, None]}},
    "https://zenodo.org/api/records/7": {"id": 7, "status": "draft", "doi": "10.5281/zenodo.7", "metadata": {"title": "Draft"}},
    "https://zenodo.org/api/records/8": 403,
    DATACITE + "10.5281/zenodo.8": {"data": {
        "type": "dois", "id": "10.5281/zenodo.8", "relationships": {"client": {"data": {"id": "cern.zenodo", "type": "clients"}}},
        "attributes": {"state": "findable", "doi": "10.5281/ZENODO.8", "titles": [{"title": "Eight"}],
                       "url": "https://zenodo.org/records/8"}}},
    "https://api.figshare.com/v2/articles/35443633/versions/2": {
        "id": 35443633, "is_public": True, "version": 2, "doi": "10.6084/m9.figshare.35443633.v2", "title": "Climate",
        "references": ["10.5555/one"]},
    "https://dataverse.harvard.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.7910%2FDVN%2FRV80FW": {
        "status": "OK", "data": {"datasetPersistentId": "doi:" + HARVARD, "versionState": "RELEASED", "versionNumber": 1,
                                 "versionMinorNumber": 0, "metadataBlocks": {"citation": {"fields": [
                                     {"typeName": "title", "value": "US 2020 General"}]}}}},
    "https://api.crossref.org/works/" + PAPER: {"status": "ok", "message": {"DOI": PAPER, "title": ["<i>Paper</i>"],
                                                                            "relation": {"references": [{"id": HARVARD}]}}},
    "https://api.crossref.org/works/10.1000/wait": 429}
WORDING = [
    ({"text": "Primary outcome: Focus at 3 months. Secondary outcome: Retention. Sample size: 120 participants. Analysis plan: Linear regression."},
     {"text": "The primary endpoint was retention, while the secondary measure was focus at 3 months. We enrolled 115 participants and used logistic regression."}),
    ({"primary": "Reading at 3 weeks", "secondary": "Recall.  "}, {"primary": "Reading at 6 weeks", "secondary": "  RECALL"}),
    ({"sample": 90}, {"sample": "N=105"}), ({"sample": "N=1,000"}, {"sample": "1000 participants"}),
    ({"sample": "120–140"}, {"sample": 110}), ({"sample": "recruited 200 participants"}, {"sample": "analyzed 192 participants"}),
    ({"primary": "Διάρκεια", "text": "Secondary: الأثر."}, {"primary": "διάρκεια", "secondary": "الأثر"}),
    ({"analysis": "Linear regression"}, {"text": "We did not use logistic regression."}),
    ({"text": "Primary: Sleep. Primary: Duration."}, {"primary": "Sleep"}), ({"primary": "word " * 500}, {"primary": "word " * 500}),
    ({"text": "Unit of analysis: one observation.", "source": "p. 3"}, {"sample": "NR", "primary": "x\u00a0y…"}),
    ({"text": "Private unrelated note. Primary outcome: صنف.", "source": "Protocol p. 5"}, {"primary": "語彙"})]
CASES = [
    *({"label": f"Wording {n}", "plan": plan, "report": reported} for n, (plan, reported) in enumerate(WORDING)),
    PAIR, {**PAIR, "report": {"primary": "Reading at 4 weeks", "source": "Manuscript p. 4"}, "finders": ["zenodo:10916799"]},
    {"registration": "h79ws", "preprint": "abcde_v2"}, {"registration": "h79ws", "preprint": "kqxy8"},
    {"registration": "nope1", "preprint": "kqxy8_v1"}, {"registration": "h79ws?view_only=secret", "preprint": "kqxy8_v1"},
    {"finders": ["zenodo:10916799", "zenodo:7", "zenodo:8", "figshare:35443633.v2", "dataverse:" + HARVARD], "doi": ZENODO},
    {"finders": ["crossref:" + PAPER], "doi": "https://doi.org/" + HARVARD.lower(), "label": "<script>alert(1)</script>"},
    {"finders": ["https://host.example/token"]}, {"finders": [ZENODO] * 6}, {"label": "password: hunter2", "plan": {"sample": 5}},
    {}, None, 5, {"plan": None}, {"plan": {"primary": 5}}, {"doi": "bad", "finders": ["zenodo:7"]},
    {"finders": ["crossref:10.1000/wait"]}, {"finders": ["zenodo:9"]}, {"plan": {"primary": "A"}, "report": {"primary": "a."}}]


class Case(TestCase):
    def setUp(self):
        self.calls = []
        self.enterContext(patch.dict(records.holds, clear=True))
        self.enterContext(patch.object(records, "open_url", self.answer))
        self.enterContext(patch.object(osf_api._http, "open", self.answer))

    def answer(self, request, timeout):
        self.assertEqual((request.get_method(), request.data), ("GET", None))
        self.calls.append(request.full_url)
        found = REPLIES.get(request.full_url, 404)
        headers = Message()
        headers["Content-Type"] = "application/json"
        if isinstance(found, int):
            raise HTTPError(request.full_url, found, "", headers, io.BytesIO())
        reply = io.BytesIO(json.dumps(found).encode())
        reply.status, reply.headers = 200, headers
        return reply

    def make(self, cases, *options):
        with TemporaryDirectory() as folder, redirect_stderr(io.StringIO()) as errors:
            path = Path(folder) / "cases.json"
            path.write_text(json.dumps(cases), encoding="utf-8")
            out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with redirect_stdout(out):
                code = review.main([str(path), *options])
            out.flush()
        return code, out.buffer.getvalue().decode(), errors.getvalue()


class Report(Case):
    def test_a_linked_pair_is_compared_with_its_sources(self):
        found, own = review.review([PAIR, {**PAIR, "report": {"primary": "Reading at 4 weeks", "source": "Manuscript p. 4"}}])
        self.assertEqual((found["status"], found["pair"]["publication_minus_registration_days"]), ("reviewed", 18))
        self.assertEqual([r["status"] for r in found["comparisons"]], ["different", "missing", "different", "different"])
        self.assertEqual(found["comparisons"][0]["planSource"], "Registration field q1 · h79ws")
        self.assertIn("= -15.", found["comparisons"][2]["note"])
        self.assertEqual((own["comparisons"][0]["status"], own["comparisons"][0]["reportSource"]), ("match", "Manuscript p. 4 (supplied)"))
        self.assertEqual(len(self.calls), 2)

    def test_an_unlinked_pair_is_blocked_and_a_wrong_id_is_never_sent(self):
        blocked, private = review.review([{"registration": "h79ws", "preprint": "abcde_v2"},
                                          {"registration": "h79ws?view_only=secret", "preprint": "kqxy8_v1"}])
        self.assertEqual((blocked["status"], blocked["comparisons"]), ("blocked", []))
        self.assertEqual(private["status"], "error")
        self.assertNotIn("secret", " ".join(self.calls))

    def test_a_rate_limit_stops_new_lookups_and_other_cases_go_on(self):
        first, second, local = review.review([{"finders": ["crossref:10.1000/wait"]}, {"finders": ["zenodo:10916799"]},
                                              {"plan": {"sample": 120}, "report": {"sample": 105}}])
        self.assertEqual([r["status"] for r in (first, second, local)], ["error", "error", "reviewed"])
        self.assertIn("rate limit", second["finders"][0]["note"])
        self.assertEqual(len(self.calls), 1)

    def test_reports_leave_out_secrets_unsafe_links_and_unused_text(self):
        results = review.review([{"label": "password: hunter2", "plan": {"text": "Private note. Primary outcome: A."},
                                  "report": {"primary": "<script>x</script>"}, "finders": ["zenodo:10916799"]}])
        for link in ("javascript:alert(1)", "https://osf.io/abc12/?view_only=x", "https://doi.org/10.1234/../other",
                     "https://osf.io.evil.example/abc12/"):
            results[0]["finders"][0]["record"]["url"] = link
            for text in (report.to_html(results), report.to_json(results)):
                with self.subTest(link):
                    for word in ("hunter2", "Private note", link):
                        self.assertNotIn(word, text)
            self.assertNotIn("<script", report.to_html(results))

    def test_a_file_that_cannot_be_read_is_explained(self):
        for cases in ([], {}, [{}] * 51):
            self.assertEqual(self.make(cases)[::2], (2, "Could not read cases. Use a JSON array of 1–50 cases in a local file up to 2 MB.\n"))
        with redirect_stderr(io.StringIO()) as errors:
            self.assertEqual((review.main([]), review.main(["--json"])), (2, 2))
        self.assertIn("Usage", errors.getvalue())


class SameAsTheBrowser(Case):
    @skipUnless(shutil.which("node"), "needs Node.js")
    def test_both_versions_give_the_same_report(self):
        stub = """import {appendFileSync} from 'node:fs';
        const replies = %s;
        globalThis.fetch = async url => {
          appendFileSync(process.env.CALLS, url + '\\n');
          const r = replies[url] ?? 404, ok = typeof r === 'object';
          return new Response(JSON.stringify(ok ? r : {}), {status: ok ? 200 : r, headers: {'content-type': 'application/json'}});
        };""" % json.dumps(REPLIES)

        def plain(text):
            return re.sub(r'(?<="version": ")[\d.]+(",\s+"generatedAt": ")[^"]+|v[\d.]+ · [\dT:.-]+Z(?=</header>)', "", text)
        with TemporaryDirectory() as folder:
            (Path(folder) / "stub.mjs").write_text(stub, encoding="utf-8")
            cases, calls = Path(folder) / "cases.json", Path(folder) / "calls"
            cases.write_text(json.dumps(CASES), encoding="utf-8")
            for option in ("--html", "--json"):
                with self.subTest(option):
                    calls.write_text("")
                    self.calls.clear()
                    records.holds.clear()
                    done = subprocess.run(["node", "--import", (Path(folder) / "stub.mjs").as_uri(), ROOT / "review/cli.mjs", cases, option],
                                          capture_output=True, encoding="utf-8", timeout=30, env={**os.environ, "CALLS": str(calls)})
                    code, text, errors = self.make(CASES, option)
                    self.assertEqual((code, errors), (done.returncode, done.stderr))
                    self.assertEqual(self.calls, calls.read_text().split())
                    self.assertEqual(plain(text), plain(done.stdout))


if __name__ == "__main__":
    main()
