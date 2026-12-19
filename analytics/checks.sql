-- Incremental D1 migration. Retain one sanitized snapshot, no raw responses.
CREATE TABLE IF NOT EXISTS registry_checks (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  checked_at TEXT NOT NULL,
  osf_search INTEGER NOT NULL CHECK (osf_search IN (0, 1)),
  osf_fetch INTEGER NOT NULL CHECK (osf_fetch IN (0, 1)),
  osf_files INTEGER NOT NULL CHECK (osf_files IN (0, 1)),
  osf_contributors INTEGER NOT NULL CHECK (osf_contributors IN (0, 1)),
  osf_compare INTEGER NOT NULL CHECK (osf_compare IN (0, 1))
);
