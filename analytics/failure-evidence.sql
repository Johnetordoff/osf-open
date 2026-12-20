-- Add before upgrading the collector. Existing errors cannot be attributed retroactively.
CREATE TABLE IF NOT EXISTS failure_hourly (
  hour TEXT NOT NULL, domain TEXT NOT NULL, client TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('tool_call','protocol_request')),
  operation TEXT NOT NULL, reason TEXT NOT NULL,
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 0 AND 599),
  rpc_code INTEGER NOT NULL, method TEXT NOT NULL, rpc TEXT NOT NULL,
  evidence TEXT NOT NULL CHECK(evidence IN
    ('verified_qa','native_account','linked_account','automation_hint','unknown')),
  events INTEGER NOT NULL CHECK(events>0),
  PRIMARY KEY(hour,domain,client,kind,operation,reason,http_status,rpc_code,method,rpc,evidence)
) WITHOUT ROWID;
