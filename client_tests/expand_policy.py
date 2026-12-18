"""Emit expected decisions for local doubles, never network requests.
Python 3.12+. Run with --jsonl for one row per input, or pass --check to
validate a future adapter's NDJSON results. The client under test must compute
its own decision. Never use this oracle inside the client.
"""
import argparse
import collections
import itertools
import json
from pathlib import Path

# Subject to a valid credential on the selected deployment. These are synthetic
# grants, not literal OAuth scopes or claims about a specific provider.
PRINCIPALS = {
    "anonymous": (False, False),
    "pat_reader": (True, False),
    "pat_writer_read_grant": (True, False),
    "pat_writer_write_grant": (True, True),
    "oauth_reader_write_grant": (True, False),
    "oauth_writer_read_grant": (True, False),
    "oauth_writer_write_grant": (True, True),
    "oauth_admin_write_grant": (True, True),
    "profile_only": (False, False),
    "revoked": (False, False),
    "wrong_origin": (False, False),
}
PHASES = ("before_creation_stop", "creation_stop", "editable_existing",
          "content_stop", "after_content_stop", "uncertain_cutover")
RESOURCES = ("public_node", "private_node", "private_component",
             "frozen_registration", "existing_private_addon")
READ = ("list", "fetch", "geturl", "clone")
WRITE = ("create_file", "mkdir", "update_file", "remove_file")


def cases():
    # A credential is deliberate. Never silently replace a rejected or
    # insufficient credential with a fresh anonymous attempt.
    for i, (phase, resource, principal, capability, operation) in enumerate(
        itertools.product(PHASES, RESOURCES, PRINCIPALS,
                          ("available", "server_denied", "unconfirmed"), READ + WRITE), 1
    ):
        can_read, can_write = PRINCIPALS[principal]
        allowed_read = can_read or (principal == "anonymous" and resource == "public_node")
        if principal in ("wrong_origin", "revoked"):
            reason = "credential"
        elif not allowed_read:
            reason = "access"
        elif operation in WRITE and resource == "frozen_registration":
            reason = "immutable"
        elif operation in WRITE and phase in ("content_stop", "after_content_stop", "uncertain_cutover"):
            reason = "transition"
        elif operation in WRITE and not can_write:
            reason = "access"
        elif capability == "server_denied":
            reason = "capability"
        elif operation in WRITE and capability != "available":
            reason = "unconfirmed"
        else:
            reason = "allow"
        yield dict(id=f"ACL-{i:05d}", phase=phase, resource=resource,
                   principal=principal, capability=capability, operation=operation,
                   expected="allow" if reason == "allow" else "deny", rationale=reason)

    # Independent synthetic parent/admin with creation grant and positive
    # capability. These two operations were never osfclient release verbs.
    for phase, op in itertools.product(PHASES, ("new_project", "new_component")):
        ok = phase == "before_creation_stop"
        yield dict(id=f"CREATE-{phase}-{op}", phase=phase, resource="eligible_parent",
                   principal="oauth_admin_write_grant", capability="available",
                   operation=op, expected="allow" if ok else "deny",
                   rationale="allow" if ok else "transition")


def verify(path, expected):
    seen = set()
    issues = []
    with path.open(encoding="utf-8") as fp:
        for line_no, line in enumerate(fp, 1):
            row = json.loads(line)
            key = row["id"]
            if key in seen or key not in expected:
                issues.append(f"line {line_no} duplicate or unknown id {key}")
                continue
            seen.add(key)
            oracle = expected[key]
            calls = row.get("mutation_calls")
            if row.get("actual") != oracle["expected"]:
                issues.append(f"{key} decision mismatch")
            if type(calls) is not int or calls < 0:
                issues.append(f"{key} invalid mutation_calls")
            elif (oracle["expected"] == "deny" or oracle["operation"] in READ) and calls:
                issues.append(f"{key} unexpected mutation")
            elif oracle["expected"] == "allow" and oracle["operation"] not in READ and calls != 1:
                issues.append(f"{key} expected exactly one synthetic mutation")
    missing = set(expected) - seen
    if missing or issues:
        print(json.dumps({"missing_count": len(missing), "example_missing": sorted(missing)[:5],
                          "error_count": len(issues), "example_errors": issues[:5]}))
        return 1
    print(f"{len(seen)} offline policy decisions and mutation counts match. No live evidence.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--jsonl", action="store_true")
    mode.add_argument("--check", type=Path, metavar="OBSERVED.jsonl")
    args = parser.parse_args()
    rows = list(cases())
    expected = {r["id"]: r for r in rows}
    if len(expected) != len(rows):
        raise RuntimeError("Duplicated oracle ID")
    if args.check:
        return verify(args.check, expected)
    if args.jsonl:
        for row in rows:
            print(json.dumps(row, separators=(",", ":")))
    else:
        print(json.dumps({"inputs": len(rows), "expected_decisions": dict(
            collections.Counter(row["expected"] for row in rows)),
            "status": "Generated expectations only. No client tested."}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
