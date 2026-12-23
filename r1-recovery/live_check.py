#!/usr/bin/env python3
"""Live acceptance of R1 recovery Finders against each campus's own repository.

    python3 r1-recovery/live_check.py 007 101     # check these campuses, one after the other
    python3 r1-recovery/live_check.py             # show the last result of every campus

A campus passes only when, in one run, the Finder answers over MCP, a search returns the
known record listed in campuses.json, an exact lookup returns the same record, page 2 moves
on by one page, and the public landing page shows the same title.

Limits, counted over the last hour from the saved receipts: 20 requests in all and 5 per
host, at least 2.2 seconds apart. A run starts only if all of it fits. The first refusal,
throttle or challenge ends the run and rests that host for an hour or longer. Nothing is
retried. Campuses with a "hold" are skipped.
"""
import argparse
import asyncio
import datetime
import html
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finders  # noqa: E402
from finders import core  # noqa: E402

RECEIPTS = os.path.join(HERE, "receipts")
PER_HOUR, PER_HOST, GAP, REST = 20, 5, 2.2, 3601
CHECKS = ("handshake", "read_only", "known_record_found", "search_and_lookup_match", "pagination_pass",
          "public_landing_title_match")


class Stop(Exception):
    """End this campus's run now."""


class Later(Stop):
    """The limits leave no room yet. Holds the time when they will."""

    def __init__(self, reason, until):
        super().__init__(reason + " until " + utc(until))
        self.until = until


class Resting(Later):
    """The host refused or challenged us. Never waited out automatically."""


def utc(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def seconds_of(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()


def runs(key):
    path = os.path.join(RECEIPTS, key + ".json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save(key, everything):
    os.makedirs(RECEIPTS, exist_ok=True)
    path = os.path.join(RECEIPTS, key + ".json")
    with open(path + ".new", "w", encoding="utf-8") as file:
        file.write(json.dumps(everything, indent=2) + "\n")
    os.replace(path + ".new", path)


def commit():
    def git(*args):
        return subprocess.run(["git", "-C", HERE, *args], capture_output=True, text=True).stdout.strip()
    code = [os.path.join(HERE, n) for n in ("finders.py", "live_check.py", "campuses.json")]
    return git("rev-parse", "HEAD") + (" with local changes" if git("status", "--porcelain", "--", *code) else "")


class Network:
    """The only way out: counts, paces, records and stops requests."""

    def __init__(self, now=time.time, sleep=time.sleep, fetch=core.fetch):
        self.now, self.sleep, self.fetch = now, sleep, fetch
        self.past = [r for name in (os.listdir(RECEIPTS) if os.path.isdir(RECEIPTS) else []) if name.endswith(".json")
                     for run in runs(name[:-5]) for r in run["requests"]]
        self.run, self.interval, self.stopped, self.save = [], GAP, None, lambda: None

    def room(self, host, count):
        """Stop unless this many more requests to this host fit the limits now."""
        now, seen = self.now(), self.past + self.run
        rest = max([seconds_of(r["rest_until"]) for r in seen if r["host"] == host and r.get("rest_until")], default=0)
        if rest > now:
            raise Resting(host + " is resting", rest)
        for limit, times in ((PER_HOUR, sorted(seconds_of(r["utc"]) for r in seen)),
                             (PER_HOST, sorted(seconds_of(r["utc"]) for r in seen if r["host"] == host))):
            recent = [t for t in times if now - t < 3601]
            excess = len(recent) + count - limit
            if excess > 0:
                raise Later("no room under %d requests an hour" % limit + (" to " + host if limit == PER_HOST else ""),
                            recent[excess - 1] + 3601)

    def __call__(self, url, deadline, method="GET", body=None, headers=None):
        try:
            return self.send(url, method, body, headers or {})
        except Stop as stop:
            self.stopped = stop  # The Finder reports any failure here as a network error; keep the reason.
            raise

    def send(self, url, method, body, headers):
        host = urllib.parse.urlsplit(url).hostname
        self.room(host, 1)
        waits = [seconds_of(r["utc"]) + 1 + (self.interval if r["host"] == host else GAP) - self.now()
                 for r in self.past + self.run]
        self.sleep(max([0] + waits))
        started = time.monotonic()
        entry = {"utc": utc(self.now()), "host": host, "method": method, "url": url, "status": None}
        if body:
            entry["body"] = body.decode()
        self.run.append(entry)
        self.save()  # Before it leaves, so that a run that is cut off still counts its requests.
        try:
            response = self.fetch(url, started + 30, method, body, headers)
        except Exception as error:
            entry["error"] = type(error).__name__ + ": " + str(error)[:200]
            raise
        kind = response.headers.get("content-type", "").split(";")[0]
        entry.update(status=response.status, type=kind, ms=round(1000 * (time.monotonic() - started)))
        if response.status != 200:  # Say who refused: the application, a proxy or a web firewall.
            entry["headers"] = {k: response.headers[k].split("?")[0][:200] for k in (
                "server", "location", "retry-after", "x-amzn-waf-action", "cf-mitigated") if k in response.headers}
        if response.status in finders.REFUSALS + (401,):
            asked = core._retry_ms(response.headers.get("retry-after")) / 1000
            entry["rest_until"] = utc(self.now() + min(max(REST, asked), 1e9))
        self.save()
        return response


def talk(options, *messages):
    """Exchange messages with the Finder over the same stdio framing that clients use."""
    text = "".join(core.to_json(dict({"jsonrpc": "2.0", "id": n}, **m)) + "\n" for n, m in enumerate(messages))
    out = io.BytesIO()
    asyncio.run(core.serve_async(options, io.BytesIO(text.encode()), out))
    replies = {r["id"]: r for r in map(json.loads, out.getvalue().decode().splitlines())}
    return [replies[n]["result"] for n in range(len(messages))]


def plain(text):
    """Compare titles without markup, entities, case or punctuation."""
    text = html.unescape(re.sub(r"<[^>]*>", " ", html.unescape(text or "")))
    return " ".join(re.findall(r"\w+", text.casefold()))


def page_titles(page):
    """Text of the places where a landing page names its record."""
    found = re.findall(r"<(title|h1)\b[^>]*>(.*?)</\1>", page, re.I | re.S)
    metas = [m for m in re.findall(r"<meta\b[^>]*>", page, re.I)
             if re.search(r"""(?:name|property)\s*=\s*["']?(?:citation_title|dc\.title|dcterms\.title|og:title)\b""", m, re.I)]
    contents = [re.search(r"""content\s*=\s*("[^"]*"|'[^']*')""", m, re.I | re.S) for m in metas]
    return [plain(x[1]) for x in found] + [plain(c[1][1:-1]) for c in contents if c]


def landing(network, url):
    """Read the public page like a plain web client. One redirect inside the same host is normal."""
    for _ in range(2):
        deadline = time.monotonic() + 30
        response = network(url, deadline, headers={"Accept": "text/html", "User-Agent": core.USER_AGENT})
        target = urllib.parse.urljoin(url, response.headers.get("location") or "")
        if response.status not in (301, 302, 303, 307, 308):
            break
        response.close()
        if (target == url or urllib.parse.urlsplit(target)[:2] != urllib.parse.urlsplit(url)[:2]
                or re.search(r"challenge|captcha|login|sign-?in|error|not_?found", target, re.I)):
            network.run[-1]["rest_until"] = utc(network.now() + REST)
            raise Stop("the landing page redirects to " + target.split("?")[0])
        url = target
    if response.status != 200:
        response.close()
        raise Stop("the landing page answered HTTP " + str(response.status))
    data = b""
    for chunk in response.chunks:
        data += chunk
        if len(data) > 4000000 or time.monotonic() > deadline:
            break
    response.close()
    return data.decode("utf-8", "replace")


def check(campus, network):
    """One acceptance run. Every check starts false and turns true only on evidence from this run."""
    # The runner paces requests itself, more slowly than the Finder would.
    options = finders.options(dict(campus, interval=0))
    network.run, network.stopped, network.interval = [], None, max(GAP, campus.get("interval", 0) / 1000)
    network.room(urllib.parse.urlsplit(options["client"].origin).hostname, 4)  # Two searches, a lookup and the page.
    run = {"campus": campus["key"], "school": campus["school"], "repository": campus["repository"],
           "finder": campus["id"], "commit": commit(), "user_agent": core.USER_AGENT, "started_utc": utc(network.now()),
           "finished_utc": utc(network.now()), "stopped": "cut off before the end", "requests": network.run,
           "checks": dict.fromkeys(CHECKS, False), "qualified": False}
    checks, sample, before = run["checks"], campus["samples"][0], runs(campus["key"])
    network.save = lambda: save(campus["key"], before + [run])

    def call(tool, **args):
        reply = talk(options, {"method": "tools/call", "params": {"name": campus["id"] + tool, "arguments": args}})[0]
        if reply.get("isError"):
            if options["client"].pause_until > core.now_ms() and network.run:  # The Finder took this for a refusal.
                network.run[-1].setdefault("rest_until", utc(network.now() + REST))
            raise network.stopped or Stop(tool[1:] + (": HTTP %s. " % network.run[-1]["status"] if network.run else ": ")
                                          + reply["content"][0]["text"])
        return reply["structuredContent"]

    core.fetch, original = finders.watched(network, options["client"]), core.fetch
    try:
        hello, listed = talk(options, {"method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                             {"method": "tools/list"})
        checks["handshake"] = hello["serverInfo"]["name"] == campus["id"].replace("_", "-") + "-finder"
        checks["read_only"] = [t["annotations"]["readOnlyHint"] for t in listed["tools"]] == [True, True]

        found = call("_search", query=sample["query"], limit=5)
        run["reported_total"] = found["reportedTotal"]
        rows = found["records"]
        ids = [r["id"] for r in rows]
        known = sample["id"].lower()  # DOIs and handles ignore case.
        row = next((r for r in rows if known in [str(r.get(k)).lower() for k in ("id", "handle", "doi")]
                    and plain(r["title"]).startswith(plain(sample["title"]))), None)
        if not row:
            run["found_instead"] = [{k: r.get(k) for k in ("id", "title", "url")} for r in rows]
            raise Stop("search did not return the known record")
        checks["known_record_found"] = True

        record = call("_record", id=row["id"])["record"]
        run["sample"] = {k: record.get(k) for k in ("id", "title", "url", "doi", "handle") if record.get(k)}
        checks["search_and_lookup_match"] = (record["id"] == row["id"] and plain(record["title"]) == plain(sample["title"]))

        if len(ids) > 1:
            second = [r["id"] for r in call("_search", query=sample["query"], limit=1, page=2)["records"]]
            checks["pagination_pass"] = second == ids[1:2]
        else:
            run["pagination_note"] = "The search found one record, so there was no second page to read."

        if campus.get("landing_needs_a_person"):
            raise Stop("landing page not opened: " + campus["landing_needs_a_person"])
        titles = page_titles(landing(network, record["url"]))
        checks["public_landing_title_match"] = any(" " + plain(record["title"]) + " " in " " + t + " " for t in titles)
        if not checks["public_landing_title_match"]:
            run["landing_titles"] = titles[:5]
            network.run[-1]["rest_until"] = utc(network.now() + REST)  # It may be a check for robots.
        del run["stopped"]
    except Stop as stop:
        run["stopped"] = str(stop)
    except Exception as error:
        run["stopped"] = type(error).__name__ + ": " + str(error)[:200]
    finally:
        core.fetch = original
    run.update(finished_utc=utc(network.now()), qualified=all(checks.values()))
    network.save()
    network.past, network.run = network.past + network.run, []
    return run


def line(campus, run):
    if not run:
        why = campus.get("hold") or campus.get("blocked")
        state = "not run" + (". " + why if why else "")
    else:
        missing = [c for c in CHECKS if not run["checks"][c]]
        state = ("PASS " if run["qualified"] else "no pass ") + run["finished_utc"] + (
            "" if run["qualified"] else " missing " + ", ".join(missing) + (" (" + run["stopped"] + ")" if run.get("stopped") else ""))
    return campus["key"] + "  " + campus["school"] + ": " + state


def main():
    parser = argparse.ArgumentParser(description="Live acceptance of R1 recovery Finders.")
    parser.add_argument("campus", nargs="*", help="three-digit campus keys")
    parser.add_argument("--wait", action="store_true", help="wait until the limits allow each campus")
    args = parser.parse_args()
    if not args.campus:
        for campus in finders.campuses():  # A run of an earlier Finder says nothing about this one.
            own = [run for run in runs(campus["key"]) if run["finder"] == campus["id"]]
            print(line(campus, own[-1] if own else None))
        return 0
    import fcntl
    os.makedirs(RECEIPTS, exist_ok=True)
    lock = os.open(RECEIPTS, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Another live check is running. Two at once cannot see each other's requests.")
    network, passed = Network(), 0
    for key in args.campus:
        while True:
            campus = {c["key"]: c for c in finders.campuses()}[key]  # A hold may have been added during a wait.
            if campus.get("hold") or campus.get("kind") not in finders.KINDS:
                print(key + "  skipped: " + (campus.get("hold") or campus.get("blocked")), flush=True)
                break
            try:
                run = check(campus, network)
            except Later as later:  # Nothing was sent.
                if not args.wait or isinstance(later, Resting):
                    print(key + "  not run: " + str(later), flush=True)
                    break
                print(key + "  waiting: " + str(later), flush=True)
                time.sleep(max(1, later.until - time.time()))
                continue
            passed += run["qualified"]
            print(line(campus, run), flush=True)
            break
    os.close(lock)
    return 0 if passed == len(args.campus) else 1


if __name__ == "__main__":
    sys.exit(main())
