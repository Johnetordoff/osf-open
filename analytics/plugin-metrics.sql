-- Additive migration before enabling exact Finder gateway attribution.
-- No user identifiers, queries, record IDs, URLs or response content.
CREATE TABLE IF NOT EXISTS plugin_daily(
  day TEXT NOT NULL,
  plugin TEXT NOT NULL,
  domain TEXT NOT NULL,
  client TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('tool_call','protocol_request')),
  traffic TEXT NOT NULL CHECK(traffic IN ('normal','qa','crawler')),
  outcome TEXT NOT NULL CHECK(outcome IN ('success','tool_error','protocol_error','rate_limited','unavailable')),
  latency TEXT NOT NULL CHECK(latency IN ('lt250ms','250-999ms','1-4.99s','5s_plus','unknown')),
  events INTEGER NOT NULL CHECK(events>=0),
  PRIMARY KEY(day,plugin,domain,client,kind,traffic,outcome,latency)
) WITHOUT ROWID;
