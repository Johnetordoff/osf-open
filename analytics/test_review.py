"""A failed check remains actionable even if the next health check passes."""
import sqlite3
import unittest
from pathlib import Path


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        for name in ["schema.sql", "checks-history.sql", "review.sql", "review.sql", "framework.sql", "framework.sql"]:
            self.db.executescript(Path(__file__).with_name(name).read_text())

    def pending(self):
        return list(self.db.execute("SELECT * FROM osf_framework_pending ORDER BY source,day"))

    def test_recurrence_after_review_and_midnight(self):
        self.db.execute("""INSERT INTO quality_daily VALUES(
            '2026-12-19','openscholarshipframework.org','registry','osf_fetch',
            'tool_error','lt250ms','normal',3)""")
        row, = self.pending()
        self.assertEqual(row["new_events"], 3)
        # A fourth failure lands during triage. Acknowledge only the three seen.
        self.db.execute("UPDATE quality_daily SET events=4")
        self.db.execute("INSERT INTO osf_reviewed(signal,reviewed,evidence) VALUES(?,?,?)",
                        (row["signal"], row["observed"], "fixture.test"))
        next_row, = self.pending()
        self.assertEqual(next_row["new_events"], 1)
        self.db.execute("""INSERT INTO quality_daily SELECT '2026-12-20',domain,client,operation,
                         outcome,latency,traffic,2 FROM quality_daily""")
        self.assertEqual([r["new_events"] for r in self.pending()], [1, 2])

    def test_sources_do_not_mix_traffic_or_domains(self):
        for domain in ("openscholarshipframework.org", "vhsark.com"):
            self.db.execute("INSERT INTO daily VALUES('2026-12-19',?,'registry','tool_call',23,6,4,8)",(domain,))
            self.db.execute("INSERT INTO daily VALUES('2026-12-19',?,'registry','protocol_request',10,0,4,8)",(domain,))
            for traffic in ("qa", "crawler", "normal"):
                self.db.execute("""INSERT INTO error_daily VALUES('2026-12-19',?,'registry','other',?,
                                  'unknown_method',-32601,200,2)""",(domain,traffic))
        rows = self.pending()
        self.assertEqual([r["new_events"] for r in rows if r["source"]=="total"],[17])
        self.assertEqual(sorted(r["traffic"] for r in rows if r["source"]=="diagnostic"),
                         ["crawler", "normal", "qa"])

    def test_transient_check_is_visible_until_review(self):
        self.db.execute("INSERT INTO registry_check_history VALUES(1,'2026-12-19T01:17:00.000Z',1,0,1,1,0)")
        self.db.execute("INSERT INTO registry_check_history VALUES(2,'2026-12-19T02:17:00.000Z',1,1,1,1,1)")
        self.assertEqual(sorted(r["operation"] for r in self.pending()),["osf_compare","osf_fetch"])
        self.db.execute("""INSERT INTO osf_reviewed(signal,reviewed,evidence)
                        SELECT signal,observed,'fixture.test' FROM osf_framework_pending""")
        self.assertEqual(self.pending(),[])

    def test_subdomains_keep_each_signal_and_exclude_unrelated_properties(self):
        for prefix in ["osf.", "api.", "zenodo.", "git.", "other-"]:
            domain = prefix + "openscholarshipframework.org"
            self.db.execute("INSERT INTO daily VALUES('d',?,'website','tool_call',5,4,2,3)", (domain,))
            self.db.execute("INSERT INTO error_daily VALUES('d',?,'website','other','normal','upstream_http',0,502,1)", (domain,))
            self.db.execute("INSERT INTO quality_daily VALUES('d',?,'website','other','tool_error','lt250ms','normal',1)", (domain,))
        rows = self.pending()
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({r["signal"] for r in rows}), 12)
        self.assertFalse(any(r["domain"].startswith("other-") for r in rows))

    def test_framework_pass_after_failed_content_does_not_erase_failure(self):
        for slot, result in [(1,"content"), (2,"pass"), (3,"content")]:
            self.db.execute("INSERT INTO framework_check_history VALUES('projects-sign-in',?,?,'page',200,?)",
                            (slot, f"2026-12-19T0{slot}:09:00.000Z", result))
        first, second = self.pending()
        self.assertEqual(first["domain"], "osf.openscholarshipframework.org")
        self.assertEqual((first["source"], first["reason"], first["http_status"]), ("framework", "content", 200))
        self.db.execute("INSERT INTO osf_reviewed(signal,reviewed,evidence) VALUES(?,1,'test')", (first["signal"],))
        self.assertEqual(self.pending(), [second])

    def test_latest_check_index_preserves_records_and_plan(self):
        for integration in ("example-a", "example-b"):
            for slot in range(3):
                self.db.execute("INSERT INTO framework_check_history VALUES(?,?,?,'page',200,'pass')",
                                (integration, slot, f"2027-01-01T0{slot}:00:00Z"))
        query = ("SELECT integration,checked_at,phase,http_status,reason FROM framework_check_history f "
                 "WHERE checked_at=(SELECT MAX(checked_at) FROM framework_check_history "
                 "WHERE integration=f.integration) ORDER BY integration")
        indexed = list(map(tuple, self.db.execute(query)))
        plan = " ".join(row[3] for row in self.db.execute("EXPLAIN QUERY PLAN " + query))
        self.assertIn("idx_framework_check_integration_checked_at_desc", plan)
        self.assertEqual(len(indexed), 2)
        self.db.execute("DROP INDEX idx_framework_check_integration_checked_at_desc")
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        # Reapplying the idempotent schema restores the index with no history loss.
        self.db.executescript(Path(__file__).with_name("framework.sql").read_text())
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.assertEqual(self.db.execute("SELECT count(*) FROM framework_check_history").fetchone()[0], 6)

    def test_pending_failure_index_preserves_queue(self):
        for slot, reason in enumerate(("pass", "schema", "pass", "http")):
            self.db.execute("INSERT INTO framework_check_history VALUES('fixture',?,?,'page',200,?)",
                            (slot, f"2027-01-01T0{slot}:00:00Z", reason))
        query = "SELECT source,count(*) n FROM osf_framework_pending GROUP BY source"
        indexed = list(map(tuple, self.db.execute(query)))
        self.assertEqual(indexed, [("framework", 2)])
        plan = " ".join(row[3] for row in self.db.execute("EXPLAIN QUERY PLAN " + query))
        self.assertIn("idx_framework_check_failures", plan)
        self.db.execute("DROP INDEX idx_framework_check_failures")
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.db.executescript(Path(__file__).with_name("framework.sql").read_text())
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))

    def test_quality_partial_index_preserves_groups(self):
        for domain in ("openscholarshipframework.org", "api.openscholarshipframework.org", "vhsark.com"):
            for outcome in ("success", "tool_error", "rate_limited"):
                for latency in ("lt250ms", "250-999ms"):
                    self.db.execute("INSERT INTO quality_daily VALUES('2027-01-02',?,'fixture','osf_fetch',?,?,'normal',2)",
                                    (domain, outcome, latency))
        query = "SELECT source,count(*) n FROM osf_framework_pending GROUP BY source"
        indexed = list(map(tuple, self.db.execute(query)))
        self.assertEqual(indexed, [("tool", 4)])
        plan = " ".join(row[3] for row in self.db.execute("EXPLAIN QUERY PLAN " + query))
        self.assertIn("idx_quality_daily_failures_cover", plan)
        self.db.execute("DROP INDEX idx_quality_daily_failures_cover")
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.db.executescript(Path(__file__).with_name("framework.sql").read_text())
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.assertEqual(self.db.execute("SELECT count(*) FROM quality_daily").fetchone()[0], 18)

    def test_daily_failure_cover_preserves_pending_rows(self):
        for domain in ("openscholarshipframework.org", "api.openscholarshipframework.org", "vhsark.com"):
            for day, kind, attempts, successes in (
                ("2027-01-02", "tool_call", 10, 8),
                ("2027-01-03", "tool_call", 10, 10),
                ("2027-01-02", "protocol_request", 10, 0),
            ):
                self.db.execute("INSERT INTO daily VALUES(?,?, 'fixture', ?, ?, ?, 0, 0)",
                                (day, domain, kind, attempts, successes))
        query = "SELECT * FROM osf_framework_pending ORDER BY signal"
        indexed = list(map(tuple, self.db.execute(query)))
        self.assertEqual(len(indexed), 2)
        self.assertEqual([r["new_events"] for r in self.db.execute(query)], [2, 2])
        plan = " ".join(row[3] for row in self.db.execute("EXPLAIN QUERY PLAN " + query))
        self.assertIn("idx_daily_unsuccessful_tool_calls", plan)
        self.db.execute("DROP INDEX idx_daily_unsuccessful_tool_calls")
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.db.executescript(Path(__file__).with_name("framework.sql").read_text())
        self.assertEqual(indexed, list(map(tuple, self.db.execute(query))))
        self.assertEqual(self.db.execute("SELECT count(*) FROM daily").fetchone()[0], 9)
