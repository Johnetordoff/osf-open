CREATE TABLE IF NOT EXISTS osf_provider_hold(provider TEXT PRIMARY KEY CHECK(provider='osf'), until_ms INTEGER NOT NULL CHECK(until_ms>=0), status INTEGER NOT NULL CHECK(status IN(429,503)), source TEXT NOT NULL CHECK(source IN('provider','fallback'))) WITHOUT ROWID;

