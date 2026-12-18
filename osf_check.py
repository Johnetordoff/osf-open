"""Bounded, public, read-only OSF contract checks. Run with --help."""
import argparse
import hashlib
from http.client import HTTPException
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import statistics
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request
from unittest.mock import patch

import osf_api as api

REFERENCE = "https://developer.osf.io/swagger.json"
BASELINE = Path(__file__).resolve().parent / "checks" / "baseline.json"
FORMAT = 1
QUERY = urlencode({"filter[title][icontains]": "coastal", "page[size]": 2})
PAGES = {"files": "files", "credits": "contributors", "default": "nodes",
         "v220": "nodes", "full": "registrations", "compact": "registrations"}
DETAIL = {"project": ("nodes", "ywsdm"), "registration": ("registrations", "7cpyw"),
          "preprint": ("preprints", "6sbgu_v2"), "profile_scope": ("scopes", "osf.users.profile_read")}
PATHS = {"root": "", **{k: f"{kind}/{guid}/" for k, (kind, guid) in DETAIL.items()},
         "credits": "nodes/ywsdm/contributors/?embed=users&page%5Bsize%5D=3",
         "files": "nodes/ywsdm/files/osfstorage/?page%5Bsize%5D=3",
         "default": "nodes/?" + QUERY, "v220": "nodes/?" + QUERY + "&version=2.20",
         "full": "registrations/?" + QUERY,
         "compact": "registrations/?" + QUERY + "&" +
                    urlencode({"fields[registrations]": api._REGISTRATION_FIELDS}),
         "anonymous": "users/me/"}
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def structural(value):
    if isinstance(value, list):
        return [structural(v) for v in value]
    if isinstance(value, dict):
        return {k: structural(v) for k, v in value.items()
                if not (isinstance(v, str) and k in {"description", "summary", "title"})
                and k not in {"examples", "example", "externalDocs"}}
    return value


def catalog(doc):
    """Index every published operation, including write methods. Never execute a spec URL."""
    paths = doc["paths"]
    if not paths or doc.get("swagger") != "2.0":
        raise ValueError("Unknown specification format")
    result = {"format": doc["swagger"], "version": doc["info"]["version"],
              "host": doc["host"], "basePath": doc["basePath"],
              "guide": digest({k: v for k, v in doc.items() if k != "paths"}),
              "operations": {}, "descriptions": {}, "fields": {}}
    for path, ops in paths.items():
        for method, op in ops.items():
            if method not in METHODS:
                continue
            name = method.upper() + " " + path
            common = ops.get("parameters", [])
            result["operations"][name] = digest(structural([common, op]))
            result["descriptions"][name] = digest([common, op])
            # Keep a readable attribute/type index for the primary research resources.
            if name not in {"GET /nodes/{node_id}/", "GET /registrations/{registration_id}/",
                            "GET /preprints/{preprint_id}/", "GET /files/{file_id}/"}:
                continue
            schema = op.get("responses", {}).get("200", {}).get("schema", {})
            schema = schema.get("items", schema)
            fields = schema.get("properties", {}).get("attributes", {}).get("properties", {})
            result["fields"][name] = {key: val.get("type", "unspecified") for key, val in fields.items()}
    if not result["operations"]:
        raise ValueError("Empty reference")
    return result


class CheckFailure(ValueError):
    """A failed assertion with an operator-safe explanation."""


def require(condition, message):
    if not condition:
        raise CheckFailure(message)


def contract(key, data):
    """Stable observations only. Keep user content, answer keys, counts and URLs out of snapshots."""
    require(isinstance(data, dict), "expected a JSON object")
    meta = data.get("meta", {})
    version = meta.get("version")
    require(isinstance(version, str) and re.fullmatch(r'2\.\d{1,3}', version), "unexpected meta.version")
    observation = {"version": version}
    if key == "root":
        require(meta.get("current_user") is None, "unexpected authenticated response")
        for route in ("nodes", "registrations", "users"):
            require(data["links"].get(route) == api._BASE + route + "/", "discovery URL changed: " + route)
        observation["collections"] = sorted(data["links"])
        observation["prevent_project_creation"] = "prevent_project_creation" in meta.get("active_flags", [])
    elif key in DETAIL:
        kind, guid = DETAIL[key]
        item = data["data"]
        require(isinstance(item, dict), "expected a resource object")
        require(item["type"] == kind and item["id"] == guid, "fixture identity or type changed")
        attrs = item["attributes"]
        require(isinstance(attrs, dict), "missing attributes")
        if key == "profile_scope":
            require(isinstance(attrs.get("description"), str), "missing scope description")
            observation["description_sha256"] = digest(attrs["description"])
        else:
            parsed = api._record(item, key, detail=True)
            require(not parsed["withdrawn"] and bool(parsed.get("title")), "fixture unavailable or untitled")
            if key == "registration":
                require(isinstance(attrs.get("registration_responses"), dict), "registration answers missing")
        for name in ("relationships", "links"):
            require(isinstance(item.get(name, {}), dict), "invalid " + name)
        observation["type"] = kind
        observation["attributes"] = sorted(attrs)
        observation["relationships"] = sorted(item.get("relationships", {}))
        observation["link_keys"] = sorted(item.get("links", {}))
    else:
        rows = data["data"]
        size = 3 if key in {"credits", "files"} else 2
        require(isinstance(rows, list) and 0 < len(rows) <= size, "empty fixture or page size ignored")
        require(all(isinstance(row, dict) and row["type"] == PAGES[key] for row in rows), "wrong page resource type")
        links = data["links"]
        require("next" in links and (links["next"] is None or isinstance(links["next"], str)),
                "unexpected pagination link")
        where = "meta" if "total" in meta else "links.meta"
        page = meta if where == "meta" else links["meta"]
        total = api._count(page.get("total"))
        require(total is not None and total >= len(rows) and api._count(page["per_page"]) == size, "invalid pagination")
        require(bool(links["next"]) == (total > size), "first-page next link disagrees with total")
        observation.update(type=PAGES[key], pagination=where)
        if key in {"files", "credits"}:
            convert = api._file if key == "files" else api._contributor
            require(all(convert(row, "ywsdm") is not None for row in rows), "unreadable listing fixture")
        else:
            if key == "v220":
                require(version == "2.20", "explicit version ignored")
            kind = "project" if PAGES[key] == "nodes" else "registration"
            parsed = search_result(key, data, kind)
            require(bool(parsed["results"]) and parsed["total"] == total, "no public results or wrong total")
            require(all("coastal" in row.get("title", "").lower() for row in parsed["results"]),
                    "title filter did not match public results")
            if key == "compact":
                require(all("registration_responses" not in row["attributes"] for row in rows),
                        "sparse fields ignored")
    return observation


def search_result(key, data, kind="registration"):
    # Exercise the actual parser without another HTTP request.
    with patch.object(api, "_read", return_value=data):
        return api.search(kind, "coastal", limit=2, compact=key == "compact")


def read(key):
    """Never follow a redirect. The anonymous request only checks its status."""
    spec = key == "reference"
    url = REFERENCE if spec else api._BASE + PATHS[key]
    req = Request(url, headers={"Accept": "application/json" if spec else "application/vnd.api+json",
                                "User-Agent": "osf-open-check/1 (+https://github.com/Johnetordoff/osf-open)"})
    result = {}
    started = time.perf_counter()
    payload = None
    try:
        try:
            response = api._http.open(req, timeout=15)
        except HTTPError as exc:
            response = exc
        with response:
            status = response.code
            result["status"] = status
            if status == 429:
                retry = response.headers.get("Retry-After", "")
                result["retry_after"] = retry if re.fullmatch(r"[a-zA-Z0-9,: -]{1,45}", retry) else "unspecified"
            if key == "anonymous":
                require(status == 401, "anonymous profile no longer returns 401")
                result["contract"] = {"status": status}
            else:
                require(status == 200, "expected HTTP 200")
                ctype = response.headers.get_content_type()
                require(ctype in {"application/json", "application/vnd.api+json"}, "unexpected content type")
                cap = 12_000_000 if spec else api._MAX_BYTES
                raw = response.read(cap + 1)
                result["body_bytes"] = len(raw)
                require(len(raw) <= cap, "response over byte budget")
                payload = json.loads(raw)
                result["contract"] = {"status": status, "media": ctype,
                                      **(catalog(payload) if spec else contract(key, payload))}
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError,
            IndexError, RecursionError, api.OSFError) as exc:
        # No HTTP body, user-provided strings or diagnostic network URLs in artifacts.
        result["error"] = str(exc) if isinstance(exc, (CheckFailure, api.OSFError)) else type(exc).__name__
    result["ms"] = round((time.perf_counter() - started) * 1000, 2)
    return result, payload


def collect():
    report = {"format": FORMAT, "utc": datetime.now(timezone.utc).isoformat(), "results": {}}
    full = None
    last = float("-inf")
    for key in ("reference", *PATHS):
        pause = last + 1 - time.perf_counter()
        if pause > 0:
            time.sleep(pause)
        last = time.perf_counter()
        row, payload = read(key)
        report["results"][key] = row
        if row.get("status") == 429:
            break
        if key == "full" and "contract" in row:
            full = search_result(key, payload)
        if key == "compact" and "contract" in row and full is not None:
            row["matches_full"] = search_result(key, payload) == full
            if not row["matches_full"]:
                row["error"] = "different registration summaries or changing search results"
    return report


def differences(old, new, prefix=""):
    """Emit field-level changes. Do not dump changing documents or raw data."""
    if old == new:
        return []
    if isinstance(old, dict) and isinstance(new, dict):
        lines = []
        for name in sorted(old.keys() | new.keys()):
            path = f"{prefix}.{name}" if prefix else name
            if name not in old:
                lines.append("+ " + path)
            elif name not in new:
                lines.append("- " + path)
            elif name == "descriptions" and "operations" in old and "operations" in new:
                for route in sorted(old[name].keys() & new[name].keys()):
                    if (old[name][route] != new[name][route] and
                            old["operations"].get(route) == new["operations"].get(route)):
                        lines.append("~ documentation or example: " + route)
            else:
                lines.extend(differences(old[name], new[name], path))
        return lines
    if isinstance(old, list) and isinstance(new, list) and all(isinstance(x, str) for x in old + new):
        return (["- " + prefix + "." + key for key in sorted(set(old) - set(new))] +
                ["+ " + prefix + "." + key for key in sorted(set(new) - set(old))])
    if isinstance(old, str) and re.fullmatch("[0-9a-f]{64}", old):
        return ["~ " + prefix + " changed"]
    return [f"~ {prefix}: {old!r} -> {new!r}"]


def problems(report):
    if report.get("format") != FORMAT or not isinstance(report.get("results"), dict):
        return ["incompatible snapshot format"]
    errors = []
    for key in ("reference", *PATHS):
        item = report["results"].get(key, {})
        if item.get("error") or not isinstance(item.get("contract"), dict) or not item.get("contract"):
            errors.append(f"{key}: HTTP {item.get('status', '-')} {item.get('error', 'missing observation')}"
                          + (f" Retry-After {item['retry_after']}" if "retry_after" in item else ""))
    return errors


def compare(base, current):
    changes = []
    for key, obs in current["results"].items():
        if "contract" in obs:
            previous = base["results"].get(key, {}).get("contract", {})
            changes += differences(previous, obs["contract"], key)
    return changes


def write_new(path, report):
    if problems(report):
        raise ValueError("An incomplete run cannot become a baseline")
    payload = json.dumps(report, sort_keys=True, indent=2) + "\n"
    with path.open("x", encoding="utf-8") as out:
        out.write(payload)


def summary(reports):
    print(f"{'case':<16} {'OK':>5} {'median ms':>11} {'median body B':>15}  response")
    for key in ("reference", *PATHS):
        rows = [r["results"].get(key, {}) for r in reports]
        good = [r for r in rows if "contract" in r and "error" not in r]
        if not good:
            print(f"{key:<16} {0:>5}  inspect failures")
            continue
        c = good[-1]["contract"]
        label = (f"{len(c['operations'])} documented operations" if key == "reference" else
                 f"HTTP {c['status']} " + c.get("version", "") + " " + c.get("pagination", ""))
        latency = statistics.median(r["ms"] for r in good)
        sizes = [r["body_bytes"] for r in good if "body_bytes" in r]
        size = str(round(statistics.median(sizes))) if sizes else "-"
        print(f"{key:<16} {len(good):>5} {latency:11.1f} {size:>15}  {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "record", "diff"], nargs="?", default="check")
    parser.add_argument("--baseline", type=Path, default=BASELINE, help="accepted snapshot to compare against")
    parser.add_argument("--out", type=Path, help="record: new snapshot path. check: new directory for receipts")
    parser.add_argument("--current", type=Path, help="diff: second receipt, no network")
    parser.add_argument("--repeat", type=int, choices=(1, 2, 3), default=1,
                        help=f"check only. Each pass makes {len(PATHS)} public API reads plus one spec read.")
    args = parser.parse_args()
    if args.action != "check" and args.repeat != 1:
        parser.error("--repeat is only for check")
    if (args.action == "diff") != bool(args.current) or (args.action == "diff" and args.out):
        parser.error("use diff with --current PATH and no --out")
    if args.action == "record":
        if not args.out or args.out.exists():
            parser.error("record requires --out NEW.json and never overwrites an existing file")
        current = collect()
        if failures := problems(current):
            print(*failures, sep="\n")
            return 2
        write_new(args.out, current)
        summary([current])
        print("Candidate written. Review it before replacing a baseline.")
        return 0

    base = json.loads(args.baseline.read_text(encoding="utf-8"))
    if problems(base):
        parser.error("baseline is incomplete or has a different format")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    runs, code = [], 0
    for i in range(args.repeat):
        current = json.loads(args.current.read_text(encoding="utf-8")) if args.current else collect()
        if args.out:
            target = args.out / f"run-{i+1}.json"
            with target.open("x", encoding="utf-8") as file:
                json.dump(current, file, indent=2, sort_keys=True)
        errors = problems(current)
        if errors and errors[0] == "incompatible snapshot format":
            parser.error(errors[0])
        changes = compare(base, current)
        print(f"Pass {i+1}  {current['utc']}  vs  {base['utc']}  {len(changes)} changes, {len(errors)} errors")
        # Escape control characters in upstream schema keys before printing.
        for line in errors + changes:
            print(" ", line.encode("unicode_escape").decode("ascii"))
        runs.append(current)
        code = max(code, 2 if errors else 1 if changes else 0)
        if errors:
            break
    summary(runs)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print("Check local paths, file formats and permissions:", type(exc).__name__, file=sys.stderr)
        sys.exit(2)
