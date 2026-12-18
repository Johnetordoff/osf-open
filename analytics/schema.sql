CREATE TABLE IF NOT EXISTS daily(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,kind TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,successes INTEGER NOT NULL DEFAULT 0,qa INTEGER NOT NULL DEFAULT 0,known_bots INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,domain,client,kind)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS installations(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,digest TEXT NOT NULL,calls INTEGER NOT NULL,PRIMARY KEY(day,domain,client,digest)) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS account_daily(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,digest TEXT NOT NULL,source TEXT NOT NULL CHECK(source IN ('native','linked')),traffic TEXT NOT NULL CHECK(traffic IN ('normal','qa')),calls INTEGER NOT NULL,PRIMARY KEY(day,domain,client,digest,source,traffic)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS account_opt_out(client TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(client,digest)) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quality_daily(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,operation TEXT NOT NULL,outcome TEXT NOT NULL,latency TEXT NOT NULL,traffic TEXT NOT NULL,events INTEGER NOT NULL,PRIMARY KEY(day,domain,client,operation,outcome,latency,traffic)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS feedback_vote(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,digest TEXT NOT NULL,purpose TEXT NOT NULL,rating TEXT NOT NULL,issue TEXT NOT NULL,traffic TEXT NOT NULL,PRIMARY KEY(day,domain,client,digest,traffic)) WITHOUT ROWID;

-- Fixed categories only; legacy errors remain unknown. No request content, identifiers or messages.
CREATE TABLE IF NOT EXISTS error_daily(day TEXT NOT NULL,domain TEXT NOT NULL,client TEXT NOT NULL,operation TEXT NOT NULL,traffic TEXT NOT NULL,reason TEXT NOT NULL,rpc_code INTEGER NOT NULL,http_status INTEGER NOT NULL,events INTEGER NOT NULL,PRIMARY KEY(day,domain,client,operation,traffic,reason,rpc_code,http_status)) WITHOUT ROWID;
