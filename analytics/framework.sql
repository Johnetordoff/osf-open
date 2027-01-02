-- Apply after review.sql. Only fixed test labels, timestamp, status and result.
CREATE TABLE IF NOT EXISTS framework_check_history (
  integration TEXT NOT NULL, slot INTEGER NOT NULL CHECK(slot BETWEEN 0 AND 167),
  checked_at TEXT NOT NULL, phase TEXT NOT NULL CHECK(phase IN ('discovery','record','page','adapter','sandbox','offline')),
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 0 AND 599),
  reason TEXT NOT NULL CHECK(reason IN ('pass','http','network','schema','protocol','content','unverified')),
  PRIMARY KEY(integration,slot)
) WITHOUT ROWID;

-- Support latest-check lookups without repeatedly scanning each integration's slots.
CREATE INDEX IF NOT EXISTS idx_framework_check_integration_checked_at_desc
  ON framework_check_history(integration, checked_at DESC);

-- Review failures without scanning passing health-check entries.
CREATE INDEX IF NOT EXISTS idx_framework_check_failures
  ON framework_check_history(checked_at, integration, phase, reason, http_status)
  WHERE reason!='pass';

-- A pending review only groups non-success outcomes. This partial covering index
-- avoids reading successful outcomes twice while leaving all source rows intact.
CREATE INDEX IF NOT EXISTS idx_quality_daily_failures_cover
  ON quality_daily(day, domain, client, traffic, operation, outcome, events)
  WHERE outcome!='success';

-- Review only unsuccessful tool-call totals without scanning successful calls.
CREATE INDEX IF NOT EXISTS idx_daily_unsuccessful_tool_calls
  ON daily(day, domain, client, attempts, successes)
  WHERE kind='tool_call' AND attempts>successes;

-- Preserve the existing review queue and every prior acknowledgment. Include
-- failures for all registered subdomains, without counting unrelated sites.
CREATE VIEW IF NOT EXISTS osf_framework_pending AS
WITH extra(source,day,domain,client,traffic,operation,reason,rpc_code,http_status,observed) AS (
  SELECT 'total',day,domain,client,'normal','all','unsuccessful',0,0,attempts-successes
    FROM daily WHERE kind='tool_call' AND attempts>successes AND domain LIKE '%.openscholarshipframework.org'
  UNION ALL
  SELECT 'tool',day,domain,client,traffic,operation,outcome,0,0,SUM(events)
    FROM quality_daily WHERE outcome!='success' AND domain LIKE '%.openscholarshipframework.org'
    GROUP BY day,domain,client,traffic,operation,outcome
  UNION ALL
  SELECT 'diagnostic',day,domain,client,traffic,operation,reason,rpc_code,http_status,events
    FROM error_daily WHERE events>0 AND domain LIKE '%.openscholarshipframework.org'
  UNION ALL
  SELECT 'framework',checked_at,
    CASE WHEN integration LIKE 'projects-%' THEN 'osf.openscholarshipframework.org'
         WHEN integration='study-ledger-pages' THEN 'study-ledger-research.pages.dev'
         WHEN integration='osf-open-example' THEN 'osf-open-research.johnetordoff.chatgpt.site'
         ELSE 'openscholarshipframework.org' END,
    integration,'crawler',phase,reason,0,http_status,1
    FROM framework_check_history WHERE reason!='pass'
), signals AS (
  SELECT json_array(source,day,domain,client,traffic,operation,reason,rpc_code,http_status) AS signal, *
  FROM extra
)
SELECT * FROM osf_review_pending
UNION ALL
SELECT s.*,s.observed-COALESCE(r.reviewed,0) AS new_events,r.evidence AS previous_evidence
FROM signals s LEFT JOIN osf_reviewed r USING(signal)
WHERE s.observed>COALESCE(r.reviewed,0);
