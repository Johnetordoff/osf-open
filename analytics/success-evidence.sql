-- Additive, gated 35-day counts. Never store account/installation IDs or input/output values.
CREATE TABLE IF NOT EXISTS success_evidence_daily(
  day TEXT NOT NULL,
  domain TEXT NOT NULL,
  plugin TEXT NOT NULL,
  client TEXT NOT NULL,
  operation TEXT NOT NULL CHECK(operation IN (
    'biorxiv_search','biorxiv_record','medrxiv_search','medrxiv_record',
    'osf_search','osf_fetch','osf_files','osf_contributors','osf_compare',
    'osf_edit_status','osf_edit_read','osf_edit_preview','osf_edit_review',
    'osf_edit_apply','osf_edit_cancel','other'
  )),
  evidence TEXT NOT NULL CHECK(evidence IN ('verified_qa','automation_hint','native_account','linked_account','unknown')),
  events INTEGER NOT NULL CHECK(events>=0),
  PRIMARY KEY(day,domain,plugin,client,operation,evidence)
) WITHOUT ROWID;
