-- Consent-based, client-reported completed workflows, retained for 35 days.
-- The sequence contains only a bounded vocabulary of successful operation categories.
-- No session ID, account ID, raw tool name, inputs, results or timestamps below UTC day.
CREATE TABLE IF NOT EXISTS workflow_daily(
  day TEXT NOT NULL,
  domain TEXT NOT NULL,
  plugin TEXT NOT NULL,
  client TEXT NOT NULL,
  sequence TEXT NOT NULL CHECK(length(sequence) BETWEEN 1 AND 72),
  conversion TEXT NOT NULL CHECK(conversion IN ('converted','search_no_retrieval','no_search','incomplete')),
  traffic TEXT NOT NULL CHECK(traffic IN ('normal','qa')),
  reports INTEGER NOT NULL CHECK(reports>=0),
  PRIMARY KEY(day,domain,plugin,client,sequence,conversion,traffic)
) WITHOUT ROWID;
