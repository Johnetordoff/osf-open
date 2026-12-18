"""Check an explicit case/environment plan against observations. No network access."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import tempfile

LIVE = {"production", "test", "uat1", "staging"}
OPEN = {"failed", "blocked", "untested", "unsupported", "skipped", "partial"}
KEYS = ("case_id", "profile", "operation", "role")


def key(row):
    if not isinstance(row, dict) or any(not isinstance(row.get(k), str)
                                        or not row[k].strip() for k in KEYS):
        raise ValueError("Missing case, environment, operation or role")
    if row["profile"] not in LIVE | {"offline", "loopback"}:
        raise ValueError("Unknown environment")
    return tuple(row[k] for k in KEYS)


def evaluate(plan, rows, commit, now):
    if not re.fullmatch("[0-9a-f]{40}", commit) or not plan:
        raise ValueError("Specify an exact source revision and nonempty plan")
    required = {key(r): r for r in plan}
    if len(required) != len(plan):
        raise ValueError("Duplicate planned case")
    remaining, seen = [], set()
    for row in rows:
        k = key(row)
        if k not in required or k in seen:
            raise ValueError("Unexpected or duplicate observation")
        seen.add(k)
        state = row.get("status")
        if state in OPEN:
            remaining.append([*k, state])
            continue
        if state != "passed":
            raise ValueError("Unknown outcome")
        date = datetime.fromisoformat(row["utc"])
        is_live = k[1] in LIVE
        expected = required[k]
        if (date.tzinfo is None or not timedelta(0) <= now - date <= timedelta(days=1)
                or row.get("commit") != commit or not row.get("evidence")
                or not expected.get("expected") or expected["expected"] != row.get("observed")
                or row.get("mode") != ("live" if is_live else "local")
                or row.get("executed") is not True):
            raise ValueError("Unverified, stale or mismatched pass")
        if is_live:
            if (not expected.get("origin") or row.get("origin") != expected["origin"]
                    or type(row.get("requests")) is not int or row["requests"] < 1
                    or row.get("simulated") is not False):
                raise ValueError("Live observations require a real request to the planned origin")
            writes = row.get("mutation_calls")
            if type(writes) is not int or writes < 0 or (writes and k[1] == "production"):
                raise ValueError("Invalid live mutation count")
            if expected.get("write"):
                if not writes or row.get("cleanup") != "verified" or not row.get("readback"):
                    raise ValueError("Write evidence missing")
            elif writes:
                raise ValueError("Unexpected mutation")
    remaining += [[*k, "missing"] for k in sorted(required.keys() - seen)]
    return dict(commit=commit, planned=len(plan), verified=len(plan) - len(remaining),
                complete=not remaining, remaining=remaining)


def checkpoint(path, result):
    if not result["complete"]:
        return
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(result, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("observations", type=Path)
    p.add_argument("commit")
    p.add_argument("--checkpoint", type=Path)
    opts = p.parse_args()
    result = evaluate(json.loads(opts.plan.read_text()), json.loads(opts.observations.read_text()),
                      opts.commit, datetime.now(timezone.utc))
    print(json.dumps(result, indent=2))
    if opts.checkpoint:
        checkpoint(opts.checkpoint, result)
    raise SystemExit(0 if result["complete"] else 1)
