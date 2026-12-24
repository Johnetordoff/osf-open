CREATE TABLE finder_quality(day TEXT NOT NULL,product TEXT NOT NULL,version TEXT NOT NULL,channel TEXT NOT NULL,operation TEXT NOT NULL,outcome TEXT NOT NULL,calls INTEGER NOT NULL,elapsed_ms INTEGER NOT NULL,PRIMARY KEY(day,product,version,channel,operation,outcome));
--> statement-breakpoint
CREATE TABLE provider_hold(source TEXT PRIMARY KEY NOT NULL,until_ms INTEGER NOT NULL);
--> statement-breakpoint
CREATE TABLE index_rate(ts INTEGER NOT NULL);
--> statement-breakpoint
CREATE INDEX index_rate_ts ON index_rate(ts);

--> statement-breakpoint
CREATE TABLE direct_rate(source TEXT NOT NULL,ts INTEGER NOT NULL);
--> statement-breakpoint
CREATE INDEX direct_rate_source_ts ON direct_rate(source,ts);
--> statement-breakpoint
CREATE TABLE continuation(handle TEXT PRIMARY KEY,source TEXT NOT NULL,token TEXT NOT NULL,expires_ms INTEGER NOT NULL);
