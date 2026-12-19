-- Private aggregate review checkpoints for OSF Open. No request bodies, IDs,
-- headers, account keys or free-text reports. Never modify the source counters.
CREATE TABLE IF NOT EXISTS osf_reviewed (
  signal TEXT PRIMARY KEY, reviewed INTEGER NOT NULL CHECK (reviewed >= 0),
  checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  evidence TEXT NOT NULL CHECK(length(evidence) BETWEEN 1 AND 160)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS osf_review_run (
  id INTEGER PRIMARY KEY CHECK(id=1),
  checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  pending_groups INTEGER NOT NULL CHECK(pending_groups>=0)
);
-- Totals, tool outcomes and diagnostic reasons describe overlapping events.
-- Examine them side by side. Only totals count non-test tool failures.
CREATE VIEW IF NOT EXISTS osf_review_counts AS
WITH sources(source,day,domain,client,traffic,operation,reason,rpc_code,http_status,observed) AS (
  SELECT 'total',day,domain,client,'normal','all','unsuccessful',0,0,attempts-successes
    FROM daily WHERE kind='tool_call' AND attempts>successes
  UNION ALL
  SELECT 'tool',day,domain,client,traffic,operation,outcome,0,0,SUM(events)
    FROM quality_daily WHERE outcome!='success'
    GROUP BY day,domain,client,traffic,operation,outcome
  UNION ALL
  SELECT 'diagnostic',day,domain,client,traffic,operation,reason,rpc_code,http_status,events
    FROM error_daily WHERE events>0
  UNION ALL
  SELECT 'check',checked_at,'openscholarshipframework.org','registry','crawler',value,'check_failed',0,0,1
    FROM registry_check_history, json_each('["osf_search","osf_fetch","osf_files","osf_contributors","osf_compare"]')
    WHERE CASE value WHEN 'osf_search' THEN osf_search WHEN 'osf_fetch' THEN osf_fetch
      WHEN 'osf_files' THEN osf_files WHEN 'osf_contributors' THEN osf_contributors
      WHEN 'osf_compare' THEN osf_compare END=0
)
SELECT json_array(source,day,domain,client,traffic,operation,reason,rpc_code,http_status) AS signal, *
FROM sources WHERE domain IN ('openscholarshipframework.org','study-ledger-research.pages.dev');
CREATE VIEW IF NOT EXISTS osf_review_pending AS
SELECT s.*,s.observed-COALESCE(r.reviewed,0) AS new_events,r.evidence AS previous_evidence
FROM osf_review_counts s LEFT JOIN osf_reviewed r USING(signal)
WHERE s.observed>COALESCE(r.reviewed,0);
