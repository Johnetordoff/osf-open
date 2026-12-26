"""On-demand, read-only Finder checks. No scheduled calls, retries or record downloads."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import html
import http.client
import json
from pathlib import Path
import re
import sys
from runpy import run_path
import subprocess
import tempfile
import threading
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CATALOG = HERE / "finder_cases"
PROTOCOL = "2025-11-25"
MAX_BODY = 2 * 1024 * 1024
cooldown = run_path(str(HERE / "cooldown.py"))


def deadline(value):
    # MCP retryAt and propagated holds are UTC strings. HTTP supplies seconds or a date.
    if isinstance(value, str) and len(value) <= 64 and "T" in value:
        try:
            return cooldown["parse_utc"](value).isoformat()
        except ValueError:
            pass
    return cooldown["utc_deadline"](value)


class Problem(Exception):
    """Only fixed diagnostic codes and validated deadlines go into the report."""
    def __init__(self, code, retry=None):
        self.code = code
        self.until = deadline(retry)
        super().__init__(code)


def require(value, code="protocol"):
    if not value:
        raise Problem(code)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


ENDPOINT = re.compile(r"https://[a-z0-9-]+\.johnetordoff\.chatgpt\.site/(?:[a-z0-9-]+/)*mcp(?:-public)?")


class Remote:
    def __init__(self, url, token=None):
        require(ENDPOINT.fullmatch(url), "bad_endpoint")
        self.url = url
        self.open = build_opener(NoRedirect).open
        self.headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                        "User-Agent": "OSF-Finder-healthcheck/1.0", "X-Finder-Test": "registry-qa"}
        if token:
            self.headers["OAI-Sites-Authorization"] = "Bearer " + token

    def __call__(self, message):
        request = Request(self.url, json.dumps(message).encode(), self.headers, method="POST")
        try:
            with self.open(request, timeout=28) as response:
                if "id" not in message:
                    require(response.status in (200, 202, 204))
                    return
                require(response.status == 200)
                if message["method"] == "initialize" and "Mcp-Session-Id" in response.headers:
                    sid = response.headers["Mcp-Session-Id"]
                    require(re.fullmatch(r"[!-~]{1,512}", sid))
                    self.headers["Mcp-Session-Id"] = sid
                body = response.read(MAX_BODY + 1)
                require(len(body) <= MAX_BODY, "oversized")
                reply = json.loads(body)
                if message["method"] == "initialize":
                    self.headers["MCP-Protocol-Version"] = PROTOCOL
                return reply
        except HTTPError as error:
            error.close()
            if error.code in (429, 503):
                raise Problem("cooldown", error.headers.get("Retry-After")) from None
            if error.code in (401, 403):
                raise Problem("access_denied") from None
            raise Problem(f"http_{error.code}") from None


def rpc(send, number, method, **params):
    msg = dict(jsonrpc="2.0", method=method, params=params)
    if number is None:
        send(msg)
        return
    reply = send(dict(msg, id=number))
    require(isinstance(reply, dict) and reply.get("jsonrpc") == "2.0"
            and type(reply.get("id")) is int and reply["id"] == number)
    if "error" in reply:
        err = reply["error"]
        if isinstance(err, dict) and limited(err):
            raise Problem("cooldown")
        raise Problem("rpc_error")
    result = reply.get("result")
    require(isinstance(result, dict))
    return result


def limited(data):
    meta = data.get("_meta") or {}
    if meta.get("rateLimited") or meta.get("diagnosticReason") == "tool_rate_limit":
        return True
    return any(str(data.get(k, "")).lower() in {
        "limit", "rate_limit", "rate_limited", "cooldown", "throttled", "daily_budget", "429", "503"
    } for k in ("error", "status", "outcome", "code")) or re.search(
        r"\b(429|503|rate[ -]?limit\w*|throttl\w*|cooldown|too many requests|limiting requests)\b",
        str(data.get("message", "")), re.I)


def cause(text):
    """Map a tool's own error text to a fixed code. Never copy the text itself."""
    text = text if isinstance(text, str) else ""
    status = re.search(r"\bHTTP ([45][0-9]{2})\b", text)
    if status:
        return "source_http_" + status[1]
    for code, pattern in (("source_redirected", "redirect"), ("source_timeout", "timeout|timed out"),
                          ("source_offline", "search is (?:not available|unavailable)"),
                          ("source_unreachable", "could not connect|endpoint unavailable|service is unavailable"),
                          ("record_unavailable", "could not be (?:confirmed|verified)")):
        if re.search(pattern, text, re.I):
            return code
    return "tool_error"


def decode(result):
    data = result.get("structuredContent")
    if data is None:
        parts = result.get("content", [])
        require(len(parts) == 1 and parts[0].get("type") == "text")
        value = parts[0].get("text")
        if result.get("isError") and (limited({"message": value}) or limited(result)):
            raise Problem("cooldown", (result.get("_meta") or {}).get("retryAfterSeconds"))
        require(not result.get("isError"), cause(value))
        data = json.loads(value)
    require(isinstance(data, dict))
    if limited(data) or limited(result):
        raise Problem("cooldown", data.get("retryAt") or (result.get("_meta") or {}).get("retryAfterSeconds"))
    require(not result.get("isError") and not data.get("error")
            and data.get("outcome") in (None, "success", "ok", "empty"),
            cause(data.get("message")))
    return data


def clean(title):
    return " ".join(unicodedata.normalize("NFC", title).split()) if isinstance(title, str) else ""


def rows(data):
    for name in ("records", "results", "items", "hits"):
        if isinstance(data.get(name), list):
            return data[name]
    for name in ("record", "item", "dataset", "article"):
        if isinstance(data.get(name), dict):
            return [data[name]]
    return [data] if "title" in data else []


def identity(row):
    require(isinstance(row, dict))
    ident = row.get("id")
    link = next((row[k] for k in ("url", "source_url", "recordURL", "landingPage", "link", "source")
                 if isinstance(row.get(k), str) and row[k].startswith("https://")), None)
    return str(ident) if ident is not None else "", clean(row.get("title")), link


def match(data, case, *, exact=False, expected=None):
    if not exact and case["search"] == "r1_search" and "rors" not in case:
        count = 1 if "campus" in case else 187
        require(data.get("requested") == data.get("queried") == count
                and data.get("partial") is False and data.get("failed") == [], "partial_scope")
    if case["search"] == "university_search":
        require(data.get("source") == case["args"]["source"], "wrong_repository")
    records = rows(data)
    require(records, "empty")
    if exact:
        require(len(records) == 1, "ambiguous_lookup")
    candidates = [(identity(r), r) for r in records]
    if "id" in case:
        hits = [(i, r) for i, r in candidates if i[0] == case["id"]]
    else:
        # Some university works have a verified source + title but no saved OpenAlex ID.
        hits = [(i, r) for i, r in candidates if i[1] == clean(case["title"])]
    require(hits, "wrong_record" if exact else "missing_record")
    require(len(hits) == 1, "ambiguous_record")
    value, record = hits[0]
    ident, title, url = value
    require(ident and title and url, "incomplete_record")
    require(title == clean(case["title"]), "title_changed")
    if "id" in case:
        require(url == case["source"], "source_changed")
    else:
        require(re.fullmatch(r"W[1-9][0-9]{0,19}", ident)
                and url == "https://openalex.org/" + ident, "source_changed")
    if "campus" in case:
        campuses, rors = record.get("campusKeys"), record.get("organizationIDs")
        require(isinstance(campuses, list) and case["campus"] in campuses
                and isinstance(rors, list) and case["ror"] in rors, "wrong_campus")
    if "rors" in case:
        affiliation = record.get("affiliation")
        require(isinstance(affiliation, dict)
                and affiliation.get("ror") in ["https://ror.org/" + r for r in case["rors"]], "wrong_campus")
    if expected:
        require(value == expected, "lookup_mismatch")
    return value


# These sites serve many Finders and refuse calls that arrive too close together.
SITE_PAUSE = {"regional-research-finders.johnetordoff.chatgpt.site": 20,
              "r1-repository-mcp-finders.johnetordoff.chatgpt.site": 20}


class Site:
    """Pace calls to one shared Finder site, whichever upstream each call uses."""
    def __init__(self, pause):
        self.lock = threading.Lock()
        self.pause = pause
        self.next_at = 0
        self.stopped = False

    def call(self, send, n, name, arguments):
        with self.lock:
            if self.stopped:
                raise Problem("site_cooldown")
            time.sleep(max(0, self.next_at - time.monotonic()))
            try:
                return decode(rpc(send, n, "tools/call", name=name, arguments=arguments))
            except Problem as problem:
                if problem.code != "cooldown" or problem.until:
                    raise
                # No upstream deadline was passed on. Stop this site, not every
                # other Finder that happens to use the same upstream.
                self.stopped = True
                raise Problem("site_cooldown") from None
            finally:
                self.next_at = time.monotonic() + self.pause


class Direct:
    """A Finder with its own site or a local process."""
    stopped = False

    @staticmethod
    def call(send, n, name, arguments):
        return decode(rpc(send, n, "tools/call", name=name, arguments=arguments))


class Budget:
    """Serialize tool calls per upstream, even across different Finder hosts."""
    def __init__(self, provider):
        self.lock = threading.Lock()
        self.pause = 1.4 if provider == "datacite" else 2.4
        self.remaining = {"openaire": 4, "digitalcommons": 20, "escholarship": 2}.get(provider)
        self.pair = threading.Lock() if self.remaining is not None else nullcontext()
        self.next_at = 0
        self.stopped = None

    def check(self):
        if self.remaining == 0 and not self.stopped:
            raise Problem("reserved")
        if self.stopped:
            raise Problem("reserved", self.stopped.until)

    def call(self, send, n, name, arguments, site=Direct):
        with self.lock:
            self.check()
            time.sleep(max(0, self.next_at - time.monotonic()))
            if self.remaining is not None:
                self.remaining -= 1
            try:
                return site.call(send, n, name, arguments)
            except Problem as problem:
                if problem.code == "cooldown":
                    self.stopped = problem
                raise
            finally:
                self.next_at = time.monotonic() + self.pause


def verify(case, send, budget, report, site=Direct):
    report["stage"] = "initialize"
    hello = rpc(send, 1, "initialize", protocolVersion=PROTOCOL, capabilities={},
                clientInfo={"name": "Finder healthcheck", "version": "1.0"})
    require(hello.get("protocolVersion") == PROTOCOL and "tools" in hello.get("capabilities", {})
            and hello.get("serverInfo", {}).get("name"), "bad_handshake")
    if case["group"] == "campus":
        expected = "r1-campus-" + case["campus"] if "campus" in case else "finder-for-r1-universities"
        require(hello["serverInfo"]["name"] == expected, "wrong_server")
    rpc(send, None, "notifications/initialized")
    report["stage"] = "tools/list"
    tools = rpc(send, 3, "tools/list").get("tools")
    require(isinstance(tools, list))
    for name in (case["search"], case["lookup"]):
        found = [t for t in tools if t.get("name") == name]
        require(len(found) == 1, "missing_tool")
        hints = found[0].get("annotations", {})
        require(hints.get("readOnlyHint") is True and not hints.get("destructiveHint"), "unsafe_tool")
    report["stage"] = "search"
    result = budget.call(send, 4, case["search"], case["args"], site)
    hit = match(result, case)
    report["stage"] = "lookup"
    args = dict(case["lookup_args"])
    if args.get("id") == "{id}":
        args["id"] = hit[0]
    details = budget.call(send, 5, case["lookup"], args, site)
    match(details, case, exact=True, expected=hit)
    report.update(status="pass", stage="complete")


# The longest that a local Finder may take over one answer, in seconds.
ANSWER_TIME = 65


@contextmanager
def local(command):
    # A separate process per case keeps each connection and its MCP state isolated.
    with tempfile.TemporaryDirectory() as output:
        entry, *args = command
        path = ROOT / entry
        if entry.startswith("institutional-finders/"):
            subprocess.run([sys.executable, "-I", "-B", str(ROOT / "institutional-finders/build.py"), output],
                           check=True, capture_output=True, timeout=30)
            path = Path(output) / entry.split("/", 1)[1]
        elif entry.startswith("r1/"):
            # The package a user installs, built from this commit for this one university.
            name = entry.split("/")[1]
            subprocess.run([sys.executable, "-I", "-B", str(ROOT / "r1/build.py"), "--output", output + "/r1",
                            "--campus", name], check=True, capture_output=True, timeout=30)
            path = Path(output) / "r1/plugins" / name / "runtime.py"
        with subprocess.Popen([sys.executable, "-I", "-B", str(path), *args], cwd=path.parent, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            def send(message):
                process.stdin.write(json.dumps(message).encode() + b"\n")
                process.stdin.flush()
                if "id" in message:
                    # Time each answer, not the process: it also waits for its turn behind other checks.
                    timer = threading.Timer(ANSWER_TIME, process.kill)
                    timer.start()
                    try:
                        line = process.stdout.readline(MAX_BODY + 1)
                    finally:
                        timer.cancel()
                    require(0 < len(line) <= MAX_BODY, "stdio_response")
                    return json.loads(line)

            try:
                yield send
            finally:
                process.kill()


PUBLIC = ("core", "regional", "europe", "repositories", "campus")
GROUPS = (*PUBLIC, "local", "connected", "manual", "draft")
# The 187 R1 packages that run on a user's computer. Run them by name only: they share DataCite with `campus`.
STANDALONE = "standalone"
# Known shared service holds. Later server-side holds always take precedence.
HOLDS = {"openalex": "2026-12-20T20:46:00+00:00", "ncbi": "2026-12-20T16:49:00+00:00"}


def shown(title):
    """A title as people read it. The packages leave out styling tags, which DataCite keeps."""
    return clean(html.unescape(re.sub("</?(?:b|i|sub|sup)>", "", title)))


def standalone():
    """The known record of each campus route, read by the locally built package instead of the hosted one."""
    hosted = {c["campus"]: c for c in json.loads((CATALOG / "campus.json").read_text(encoding="utf-8")) if "campus" in c}
    for row in run_path(str(ROOT / "r1/build.py"))["campuses"]():
        case, doi = hosted[row["campus"]], row["known_id"].lower()
        yield dict(key="standalone-" + row["campus"], name=case["name"], provider="datacite", search="r1_search",
                   args={"query": row["known_query"], "limit": 8}, lookup="r1_record", lookup_args={"id": doi}, id=doi,
                   title=shown(case["title"]), source="https://doi.org/" + doi, rors=row["rors"], evidence=case["evidence"],
                   stdio=["r1/" + row["slug"] + "/runtime.py"], group=STANDALONE)


def catalog():
    by_key = {c["key"]: c for c in standalone()}
    for group in GROUPS:
        entries = json.loads((CATALOG / (group + ".json")).read_text(encoding="utf-8"))
        require(entries, "empty_group")
        for c in entries:
            key = c["key"]
            require(re.fullmatch("[a-z0-9-]+", key) and key not in by_key
                    and key not in (*GROUPS, STANDALONE, "all", "public"), "duplicate_or_invalid_key")
            require(c["title"] and c["provider"] and c["source"].startswith("https://"), "bad_work")
            if group != "manual":
                require(c["args"] and c["search"] and c["lookup"], "missing_test")
                require(c.get("id") or (c["provider"] == "openalex" and c["args"]["source"]
                        and c["lookup_args"]["id"] == "{id}"), "missing_id")
                require(c.get("id", "{id}") in c["lookup_args"].values(), "wrong_lookup_id")
            if group in PUBLIC:
                require(ENDPOINT.fullmatch(c["url"]), "bad_endpoint")
            if group == "connected":
                require(re.fullmatch("[a-z0-9-]+", c["site"]), "bad_site")
            if group == "local":
                entry, *args = c["stdio"]
                require((not args and re.fullmatch(
                    "(plugins(/claude|/r1-repositories)?|institutional-finders)/finder-for-[a-z0-9-]+/runtime.py", entry))
                    or (entry in ("addons/science-finders/finder.py", "analytics/bundle_source.py")
                        and args == [key.removeprefix("local-")]),
                    "bad_stdio")
            by_key[key] = dict(c, group=group)
    return by_key


def select(cases, selectors):
    chosen = {}
    for selector in selectors:
        if selector in cases:
            chosen[selector] = cases[selector]
        else:
            groups = {"all": GROUPS, "public": PUBLIC}.get(selector, (selector,))
            require(all(g in (*GROUPS, STANDALONE) for g in groups), "unknown_selector")
            chosen.update((k, c) for k, c in cases.items() if c["group"] in groups)
    require(chosen, "empty_selection")
    return list(chosen.values())


def check(case, budget, access, site=Direct):
    # A provider with an hourly allowance must reserve both calls together.
    with budget.pair:
        return check_one(case, budget, access, site)


def check_one(case, budget, access, site=Direct):
    started = time.monotonic()
    group = case["group"]
    report = dict(key=case["key"], group=group, stage="preflight", status="fail")
    if group == "manual":
        return dict(report, status="blocked", reason="manual_review")
    if group == "draft":
        return dict(report, status="blocked", reason="source_page_hold" if case.get("hold") else "not_deployed")
    if group == "connected" and not access.get(case["site"]):
        return dict(report, status="blocked", reason="sign_in_required")
    until = HOLDS.get(case["provider"])
    if until and datetime.fromisoformat(until) > datetime.now(timezone.utc):
        return dict(report, status="deferred", reason="reserved", retry_not_before=until)
    try:
        budget.check()
        if budget.remaining == 1:
            raise Problem("reserved")
        if site.stopped:
            raise Problem("site_cooldown")
        if group in ("local", STANDALONE):
            with local(case["stdio"]) as send:
                verify(case, send, budget, report, site)
        else:
            if group == "connected":
                site = case["site"]
                send = Remote(f"https://{site}.johnetordoff.chatgpt.site/mcp", access[site])
            else:
                send = Remote(case["url"])
            verify(case, send, budget, report, site)
    except Problem as problem:
        report["reason"] = problem.code
        if problem.code in ("cooldown", "reserved"):
            if not budget.stopped:
                budget.stopped = problem
            report["status"] = "deferred"
        elif problem.code == "site_cooldown":
            report["status"] = "deferred"
        if problem.until:
            report["retry_not_before"] = problem.until
    except (OSError, http.client.HTTPException, subprocess.SubprocessError):
        report["reason"] = "transport"
    except (ValueError, AttributeError, KeyError, IndexError, TypeError, RecursionError):
        report["reason"] = "malformed_response"
    report["ms"] = int((time.monotonic() - started) * 1000)
    return report


def run(cases, access):
    budgets = {c["provider"]: Budget(c["provider"]) for c in cases}
    sites = {host: Site(pause) for host, pause in SITE_PAUSE.items()}
    # Rotate the five OpenAIRE cases when a sweep cannot fit in the hourly budget.
    ordered = list(cases)
    indexes = [i for i, c in enumerate(cases) if c["provider"] == "openaire"]
    if len(indexes) > 2:
        start = (int(time.time() // 3600) * 2) % len(indexes)
        for i, j in zip(indexes, indexes[start:] + indexes[:start]):
            ordered[i] = cases[j]
    results = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(check, c, budgets[c["provider"]], access,
                               sites.get(urlsplit(c.get("url", "")).netloc, Direct)) for c in ordered]
        for job in as_completed(futures):
            row = job.result()
            results.append(row)
            print(row["status"], row["key"], row["stage"], row.get("reason", "-"),
                  f"{row['ms']} ms" if "ms" in row else "", flush=True)
    return sorted(results, key=lambda r: r["key"])


def summary(report):
    lines = ["## Finder live checks", "", report["started_utc"], "",
             "| Group | Pass | Fail | Deferred | Blocked |", "|---|---:|---:|---:|---:|"]
    for group in (*GROUPS, STANDALONE, "total"):
        totals = Counter(r["status"] for r in report["results"] if group in ("total", r["group"]))
        if totals:
            lines.append(f"| {group} | {totals['pass']} | {totals['fail']} | "
                         f"{totals['deferred']} | {totals['blocked']} |")
    lines.extend(["", "Only a matching search and separate lookup count as a pass.", ""])
    for row in report["results"]:
        if row["status"] != "pass":
            lines.append("- `{key}` {status} at {stage} ({reason})".format(**row)
                         + (f" after {row['ms'] / 1000:.1f} s" if "ms" in row else "")
                         + (" until " + row["retry_not_before"] if row.get("retry_not_before") else ""))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selectors", nargs="*", help="public (default), all, a group or specific keys")
    parser.add_argument("--list", action="store_true", help="show pinned works without network calls")
    parser.add_argument("--json", type=Path, help="write sanitized JSON results")
    parser.add_argument("--summary", type=Path, help="write a Markdown summary")
    parser.add_argument("--access", type=Path, help="local owner-only JSON of site credentials")
    options = parser.parse_args(argv)
    try:
        cases = select(catalog(), options.selectors or (["all"] if options.list else ["public"]))
        if options.list:
            for c in cases:
                print(c["group"], c["key"], c.get("id") or c["args"]["source"],
                      c["title"], c["source"], sep="\t")
            return 0
        access = {}
        if options.access:
            path = options.access.resolve()
            require(not path.is_relative_to(ROOT) and not path.stat().st_mode & 0o077, "access_permissions")
            access = json.loads(path.read_text())
            require(isinstance(access, dict) and all(isinstance(s, str) and re.fullmatch(r"[!-~]+", s)
                                                    for s in access.values()), "access_format")
    except Problem as error:
        parser.error(error.code)
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        parser.error("Cannot read the catalog or access configuration")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows_out = run(cases, access)
    report = dict(started_utc=started, totals=dict(Counter(r["status"] for r in rows_out)), results=rows_out)
    print(summary(report))
    if options.json:
        options.json.write_text(json.dumps(report, indent=2) + "\n")
    if options.summary:
        options.summary.write_text(summary(report))
    return 1 if any(r["status"] != "pass" for r in rows_out) else 0


if __name__ == "__main__":
    raise SystemExit(main())
