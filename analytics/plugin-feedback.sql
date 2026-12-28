-- Additive migration for the signed-in plugin feedback form. Apply before the collector.
-- Fixed choices and a per-plugin daily keyed code only. No free text or account IDs.
CREATE TABLE IF NOT EXISTS plugin_feedback_v2 (
  day TEXT NOT NULL, plugin TEXT NOT NULL, digest TEXT NOT NULL CHECK(length(digest)=64),
  client TEXT NOT NULL, found TEXT NOT NULL CHECK(found IN ('','yes','partly','no')),
  accurate TEXT NOT NULL CHECK(accurate IN ('','yes','partly','no','unsure')),
  improve TEXT NOT NULL CHECK(improve IN ('','accuracy','missing_results','relevance','speed','usability','access','language','other')),
  traffic TEXT NOT NULL CHECK(traffic='verified'), CHECK(found<>'' OR accurate<>'' OR improve<>''),
  PRIMARY KEY(day,plugin,digest)
) WITHOUT ROWID;
