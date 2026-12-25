#!/usr/bin/env python3
"""Live acceptance of R1 recovery Finders against each campus's own repository.

    python3 r1-recovery/live_check.py 133 171     # check these campuses, one after the other
    python3 r1-recovery/live_check.py             # show the last result of every campus

A campus passes only when, in one run, the Finder answers over MCP, a search returns the
known record listed in campuses.json, an exact lookup returns the same record, page 2 moves
on by one page, and the public landing page shows the same title.

Limits, counted over the last hour from the saved receipts: 20 requests in all and 5 per
host, at least 2.2 seconds apart. A run starts only if its four usual requests fit, and with
--robots one more, for the site's robots.txt. The first refusal, throttle or challenge ends
the run and rests that host for an hour or longer. Nothing is retried. Campuses with a "hold"
are skipped.
"""
import argparse
import asyncio
import datetime
import functools
import hashlib
import html
import inspect
import io
import json
import math
import os
import re
import string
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
RULES = 2  # Raise this whenever a check gets stricter. Every earlier result then counts as one of an earlier version.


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
    code = [os.path.join(HERE, n) for n in (
        "finders.py", "live_check.py", "campuses.json", "../scripts/finders/finder_core.py", "../scripts/finders/finder_text.py")]
    changed = git("status", "--porcelain", "--", *code)
    return (git("rev-parse", "HEAD") or "unknown") + (" with local changes" if changed else "")


source = functools.lru_cache(None)(inspect.getsource)


def fingerprint(campus):
    """What a pass speaks for: the rules of the check, the client name, this campus's settings, its adapter and the code
    that all Finders share. Not the translated messages in finder_text.py, which change no request and no record."""
    settings = {k: v for k, v in campus.items() if k not in (
        "hold", "incident", "note", "samples", "terms", "landing_needs_a_person")}
    adapter, shared = finders.KINDS.get(campus.get("kind")), source(finders) + source(core)
    for other in finders.KINDS.values():  # A change to another repository's adapter changes nothing here.
        shared = shared.replace(source(other), "")
    text = "\n".join([str(RULES), core.USER_AGENT, json.dumps(settings, sort_keys=True), source(adapter) if adapter else "",
                      shared])
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Network:
    """The only way out: counts, paces, records and stops requests."""

    def __init__(self, now=time.time, sleep=time.sleep, fetch=core.fetch):
        self.now, self.sleep, self.fetch = now, sleep, fetch
        self.past = [r for name in (os.listdir(RECEIPTS) if os.path.isdir(RECEIPTS) else []) if name.endswith(".json")
                     for run in runs(name[:-5]) for r in run["requests"]]
        self.run, self.interval, self.stopped, self.save = [], GAP, None, lambda: None
        self.rules, self.unread = {}, {}  # What each robots.txt says, or why it could not be read.
        self.kept = 0  # The pause in seconds that the tool keeps for the people who run it.

    def room(self, *hosts):
        """Stop unless these requests, one for each host named, all fit the limits now."""
        now, seen, each = self.now(), self.past + self.run, sorted(set(hosts))
        for host in each:
            rest = max([seconds_of(r["rest_until"]) for r in seen if r["host"] == host and r.get("rest_until")], default=0)
            if rest > now:
                raise Resting(host + " is resting", rest)
        for limit, host, count in [(PER_HOUR, None, len(hosts))] + [(PER_HOST, h, hosts.count(h)) for h in each]:
            recent = sorted(t for t in (seconds_of(r["utc"]) for r in seen if host in (None, r["host"])) if now - t < 3601)
            excess = len(recent) + count - limit
            if excess > 0:
                raise Later("no room under %d requests an hour" % limit + (" to " + host if host else ""),
                            recent[excess - 1] + 3601)

    def pause(self, host):
        """Wait until the next request to this host may leave."""
        waits = [seconds_of(r["utc"]) + 1 + (self.interval if r["host"] == host else GAP) - self.now()
                 for r in self.past + self.run]
        self.sleep(max([0] + waits))

    def rest(self, seconds=0):
        """Rest the host of the last request for an hour or longer, here and for every Finder on this computer."""
        entry = self.run[-1]
        entry["rest_until"] = max(entry.get("rest_until", ""), utc(self.now() + min(max(REST, seconds + 1), 1e9)))
        finders.take_turn(entry["host"], rest_until=int(1000 * seconds_of(entry["rest_until"])))

    def __call__(self, url, deadline, method="GET", body=None, headers=None):
        try:
            return self.send(url, method, body, headers or {})
        except Stop as stop:
            self.stopped = stop  # The Finder reports any failure here as a network error; keep the reason.
            raise

    def send(self, url, method, body, headers):
        host = urllib.parse.urlsplit(url).hostname
        rules = self.rules.get(host)
        if rules and rules.closes(url):
            raise Stop("robots.txt closes " + url.split("?")[0] + " to programs")
        if rules and rules.delay == math.inf:
            raise Stop("robots.txt asks for a pause that this program cannot read. Read the file yourself")
        if rules and rules.delay > self.kept:
            raise Stop('robots.txt asks for %g second%s between two requests. Set "interval" in campuses.json to %d first' % (
                rules.delay, "" if rules.delay == 1 else "s", max(1000 * GAP, math.ceil(1000 * rules.delay))))
        self.room(host)
        self.pause(host)
        started = time.monotonic()
        # The host rests until its answer is known, in case the run is cut off and the answer was a refusal.
        # A site can put the visitor's address into a page address, so those are saved without their query.
        address = url.split("?")[0] if "html" in headers.get("Accept", "") else url
        entry = {"utc": utc(self.now()), "host": host, "method": method, "url": address, "status": None,
                 "rest_until": utc(self.now() + REST)}
        if body:
            entry["body"] = body.decode()
        self.run.append(entry)
        self.save()  # Before it leaves, so that a run that is cut off still counts its requests.
        try:
            response = self.fetch(url, started + 30, method, body, headers)
        except Exception as error:
            entry["error"] = reason(error)
            del entry["rest_until"]
            raise
        del entry["rest_until"]
        kind = response.headers.get("content-type", "").split(";")[0]
        entry.update(status=response.status, type=kind, ms=round(1000 * (time.monotonic() - started)))
        if response.status != 200:  # Say who refused: the application, a proxy or a web firewall.
            entry["headers"] = {k: response.headers[k].split("?")[0][:200] for k in (
                "server", "location", "retry-after", "x-amzn-waf-action", "cf-mitigated") if k in response.headers}
        if response.status in finders.REFUSALS + (401,):
            self.rest(core._retry_ms(response.headers.get("retry-after")) / 1000)
        self.save()
        return response


def reason(error):
    """What went wrong. A failed connection keeps its cause in "reason", and the cleaner would take its text for a tag."""
    return core.clean(type(error).__name__ + ": " + str(getattr(error, "reason", None) or error), 200)


def talk(options, *messages):
    """Exchange messages with the Finder over the same stdio framing that clients use."""
    text = "".join(core.to_json(dict({"jsonrpc": "2.0", "id": n}, **m)) + "\n" for n, m in enumerate(messages))
    out = io.BytesIO()
    asyncio.run(core.serve_async(options, io.BytesIO(text.encode()), out))
    replies = {r["id"]: r for r in map(json.loads, out.getvalue().decode().splitlines())}
    return [replies[n]["result"] for n in range(len(messages))]


def plain(text):
    """Compare titles without markup, entities, case or punctuation."""
    text = html.unescape(re.sub(r"<[^<>]*>", " ", html.unescape(text or "")))
    return " ".join(re.findall(r"\w+", text.casefold()))


def page_titles(page):
    """Text of the places where a landing page names its record."""
    def tags(names):  # Each tag and the text after it. One pattern for both could take hours on a broken page.
        return [part.partition(">")[::2] for part in re.split(r"<(?=(?:%s)\b)" % names, page, flags=re.I)[1:]]
    found = [re.split(r"</(?:title|h1)\b", text, maxsplit=1, flags=re.I) for _, text in tags("title|h1")]
    metas = [m for m, _ in tags("meta")
             if re.search(r"""(?:name|property)\s*=\s*["']?(?:citation_title|dc\.title|dcterms\.title|og:title)\b""", m, re.I)]
    contents = [re.search(r"""content\s*=\s*("[^"]*"|'[^']*')""", m, re.I | re.S) for m in metas]
    return [plain(x[0]) for x in found if len(x) > 1] + [plain(c[1][1:-1]) for c in contents if c]


def landing(network, url):
    """Read the public page like a plain web client. One redirect inside the same host is normal."""
    for _ in range(2):
        response = network(url, 0, headers={"Accept": "text/html", "User-Agent": core.USER_AGENT})
        deadline = time.monotonic() + 30  # For reading. The runner may have paused for a minute before it asked.
        target = urllib.parse.urljoin(url, response.headers.get("location") or "")
        if response.status not in (301, 302, 303, 307, 308):
            break
        response.close()
        if (target == url or urllib.parse.urlsplit(target)[:2] != urllib.parse.urlsplit(url)[:2]
                or re.search(r"challenge|captcha|login|sign-?in|error|not_?found", target, re.I)):
            network.rest()
            raise Stop("the landing page redirects to " + target.split("?")[0])
        url = target
    if response.status != 200:
        response.close()
        if response.status not in (404, 410):  # Anything else is the site turning a program away.
            network.rest()
        raise Stop("the landing page answered HTTP " + str(response.status))
    data = b""
    for chunk in response.chunks:
        data += chunk
        if len(data) > 4000000 or time.monotonic() > deadline:
            break
    response.close()
    return data.decode("utf-8", "replace")


def coded(text):
    """An address as RFC 9309 compares it: letters, digits and -._~ are never written as codes, and all codes in capitals."""
    return re.sub("%[0-9A-Fa-f]{2}", lambda code: urllib.parse.quote(urllib.parse.unquote_to_bytes(code[0]), ""), text)


class Rules:
    """What a robots.txt asks of this program, read as RFC 9309 says: all groups that name it count together, or else all
    those for every program, and the longest line that covers an address decides. Python's own reader overlooks groups in
    some versions. Most doubts count as closed: a "Disallow" above the first group belongs to those for every program, and
    one that fits only the decoded address closes it too. No "Allow" outweighs a "Disallow" with a *, because its length can
    be measured in two ways. But a line with a pause ends a list of names, as in Python's reader. By the letter of the
    standard, the list goes on. "known" is false for a text that is no robots.txt, such as a check for robots."""

    def __init__(self, text):
        own = core.USER_AGENT.split("/")[0].lower()
        text, groups, names, naming, keys = re.sub(r"^[\ufeff\s]+", "", text), {"*": []}, {"*"}, False, set()
        for line in text.splitlines():
            key, _, value = line.split("#")[0].partition(":")
            key, value = re.sub(r"[\s_-]", "", key).lower(), value.strip()
            keys.add(key)
            if key == "useragent":  # Several in a row name one group. Only two names matter here.
                names, naming = (names if naming else set()) | {re.split(r"[/\s]", value.lower())[0]} & {own, "*"}, True
                for name in names:
                    groups.setdefault(name, [])
            elif key in ("allow", "disallow", "crawldelay", "requestrate"):
                naming = False
                # An "Allow" opens nothing above the first group or without its first slash.
                if value and (key != "allow" or "useragent" in keys and value[0] in "/*"):
                    for name in names:
                        groups[name].append((key, value))
        lines = groups.get(own, groups["*"])
        self.known = not text.startswith("<") and (keys <= {""} or bool(keys & {"useragent", "disallow", "sitemap"}))
        self.lines = [(urllib.parse.quote(value if value[0] in "/*" else "/" + value, string.printable), key == "allow")
                      for key, value in lines if key.endswith("allow")]  # A letter outside ASCII counts as its codes.
        self.delay = max([float(value) if re.fullmatch(r"[0-9]+(\.[0-9]*)?", value) else math.inf  # Such as "10s" or "1/10".
                          for key, value in lines if not key.endswith("allow")], default=0)

    def closes(self, url):
        path, longest = url[len(urllib.parse.urljoin(url, "/")) - 1:] or "/", (0, True)
        for line, allow in self.lines:
            fits = [self.covers(line, path, read) for read in (coded, urllib.parse.unquote)]
            if all(fits) or any(fits) and not allow:
                length = len(urllib.parse.unquote(line).replace("*", "")) if allow else math.inf if "*" in line else len(line)
                longest = max(longest, (length, allow))  # Of two equally long lines, the one that allows.
        return not longest[1]

    @staticmethod
    def covers(line, path, read):
        """A line covers every path that starts with it. * stands for any text, and $ at the end for the end of the path."""
        first, *rest = map(read, line.removesuffix("$").split("*"))
        path = read(path)
        if not path.startswith(first):
            return False
        at = len(first)
        for part in rest:
            found = path.find(part, at)
            if found < 0:
                return False
            at = found + len(part)
        return not line.endswith("$") or at == len(path) or bool(rest) and path.endswith(rest[-1])


def ready(campus, network, extra=0):
    """Begin a run. Stop unless all its requests can follow now, and this many more to its host. Returns the tool, its
    host and the host of the public page, if the program opens that page."""
    network.run, network.stopped, network.interval = [], None, max(GAP, campus.get("interval", 0) / 1000)
    options = finders.options(dict(campus, interval=0))  # The runner paces requests itself, more slowly than the Finder would.
    host = urllib.parse.urlsplit(options["client"].origin).hostname
    page = urllib.parse.urlsplit(campus.get("site") or campus.get("pages") or options["client"].origin).hostname
    pages = [] if campus.get("landing_needs_a_person") else [page]
    # Two searches, a lookup and the public page, which can be on another host. For more than ten hits, there is often a third search.
    searches = 3 if getattr(finders.KINDS[campus["kind"]], "whole", False) else 2
    network.room(*[host] * (extra + searches + 1), *pages)
    rest = finders.rests(host)
    if rest:
        raise Resting(host + " is resting for a Finder on this computer", min(rest / 1000, network.now() + 1e9))
    try:
        finders.take_turn(host)  # Counts nothing here.
    except finders.FinderError:
        raise Later("Finders on this computer use both turns of " + host, network.now() + 62) from None
    return options, host, pages


def read_rules(campus, network):
    """Ask the site for its robots.txt, once in a run of this program whatever comes back, and only if the check can
    follow. Later requests keep to it. Returns why the check cannot go on, or nothing. A site without the file (HTTP 404)
    has no rules."""
    if getattr(finders.KINDS[campus["kind"]], "shared", 0):  # The site would count this request, but those Finders would not.
        return "leave out --robots here, because several Finders share this site's limit. Read its robots.txt yourself first"
    origin = "https://" + urllib.parse.urlsplit(finders.options(campus)["client"].origin).netloc
    host = urllib.parse.urlsplit(origin).hostname
    if host in network.rules or host in network.unread:
        return network.unread.get(host)
    ready(campus, network, 1)
    run = {"campus": campus["key"], "school": campus["school"], "repository": campus["repository"], "finder": None,
           "purpose": "Read what the site asks of programs.", "commit": commit(), "user_agent": core.USER_AGENT,
           "started_utc": utc(network.now()), "finished_utc": utc(network.now()), "requests": network.run,
           "checks": dict.fromkeys(CHECKS, False), "qualified": False}
    before, problem = runs(campus["key"]), None
    network.save = lambda: save(campus["key"], before + [run])
    try:
        response = network(origin + "/robots.txt", 0, headers={"Accept": "text/plain", "User-Agent": core.USER_AGENT})
        data, deadline = b"", time.monotonic() + 30
        for chunk in response.chunks if response.status == 200 else ():
            data += chunk
            if len(data) > 512000 or time.monotonic() > deadline:
                problem = "it takes more than 500 KiB or 30 seconds"
                break
        response.close()
        rules = Rules(data.decode("utf-8", "replace"))
        if response.status not in (200, 404) or not rules.known:
            problem = "HTTP %s, %s" % (response.status, network.run[-1]["type"] or "no type")
        elif response.status == 200 and len(data) < core.js_number(response.headers.get("content-length")):
            problem = problem or "the answer broke off"  # Python reports no error here.
    except Later:
        raise
    except Exception as error:
        problem = reason(error)
    if problem:
        if network.run[-1]["status"]:  # An answer, but not the file. It may be a check for robots.
            network.rest()
        run["stopped"] = network.unread[host] = "robots.txt could not be read: " + problem
    else:
        network.rules[host] = rules
    run["finished_utc"] = utc(network.now())
    network.save()
    network.past, network.run = network.past + network.run, []
    return run.get("stopped")


def check(campus, network):
    """One acceptance run. Every check starts false and turns true only on evidence from this run."""
    options, host, pages = ready(campus, network)
    whole = getattr(finders.KINDS[campus["kind"]], "whole", False)
    network.kept = campus.get("interval", 0) / 1000  # Without this setting, a tool lets two requests leave together.
    run = {"campus": campus["key"], "school": campus["school"], "repository": campus["repository"],
           "finder": campus["id"], "fingerprint": fingerprint(campus), "commit": commit(),
           "user_agent": core.USER_AGENT, "started_utc": utc(network.now()),
           "finished_utc": utc(network.now()), "stopped": "cut off before the end", "requests": network.run,
           "pages": [], "checks": dict.fromkeys(CHECKS, False), "qualified": False}
    checks, sample, before = run["checks"], campus["samples"][0], runs(campus["key"])
    network.save = lambda: save(campus["key"], before + [run])

    def call(tool, **args):
        network.pause(host)  # First, so that the Finder counts its turn at the time of sending.
        reply = talk(options, {"method": "tools/call", "params": {"name": campus["id"] + tool, "arguments": args}})[0]
        if reply.get("isError"):
            if options["client"].pause_until > core.now_ms() and network.run:  # The Finder took this for a refusal.
                network.rest()
            sent = network.run[-1] if network.run else {}  # A request without an answer has an error and no status.
            cause = "HTTP %s. " % sent["status"] if sent.get("status") else sent.get("error", "").rstrip(":") + ". "
            raise network.stopped or Stop(tool[1:] + ": " + (cause if sent else "") + reply["content"][0]["text"])
        return reply["structuredContent"]

    def search(query, limit, page=1):
        """The records of one page, how many rows it had and how many hits there are. The IDs go on file."""
        found = call("_search", query=query, limit=limit, page=page)
        rows, omitted, total = found["records"], found["omittedCount"], found["reportedTotal"]
        run["pages"].append({"query": query, "limit": limit, "page": page, "total": total, "omitted": omitted,
                             "ids": [r["id"] for r in rows]})
        return rows, len(rows) + omitted, len(rows) + omitted if total is None else total

    core.fetch, original = finders.watched(network, options["client"]), core.fetch
    try:
        hello, listed = talk(options, {"method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                             {"method": "tools/list"})
        checks["handshake"] = hello["serverInfo"]["name"] == campus["id"].replace("_", "-") + "-finder"
        checks["read_only"] = [t["annotations"]["readOnlyHint"] for t in listed["tools"]] == [True, True]

        rows, read, total = search(sample["query"], 10)  # Some repositories list the newest first.
        run["reported_total"] = run["pages"][0]["total"]
        known = sample["id"].lower()  # DOIs and handles ignore case.
        row = next((r for r in rows if known in [str(r.get(k)).lower() for k in ("id", "handle", "doi")]
                    and plain(r["title"]) == plain(sample["title"])), None)
        if not row:
            run["found_instead"] = [{k: r.get(k) for k in ("id", "title", "url")} for r in rows]
            raise Stop("the known record is not among the first %d results" % len(rows))
        checks["known_record_found"] = True

        record = call("_record", id=row["id"])["record"]
        run["sample"] = {k: record.get(k) for k in ("id", "title", "url", "doi", "handle") if record.get(k)}
        checks["search_and_lookup_match"] = record["id"] == row["id"] and plain(record["title"]) == plain(row["title"])

        # Page 2 of five is the end of the first ten, so its records are known. Where every answer starts with the first
        # hit, it would be the same request again and prove nothing. There, page 2 of ten has to bring new records.
        query = sample["query"]

        def enough():
            return total > 10 if whole else len(rows) > 1
        if not enough() and campus["samples"][1:]:  # Page through a broader search.
            network.room(host, host, *pages)
            query = run["paging_query"] = campus["samples"][1]["query"]
            rows, read, total = search(query, 10)
        if enough():
            size = 10 if whole else 5 if len(rows) > 5 else 1
            second, more, _ = search(query, size, 2)
            ids, new = ([r["id"] for r in part] for part in (rows, second))
            if size == 1:
                checks["pagination_pass"] = new == ids[1:2]
            elif size == 5:  # Both pages leave out the same unusable rows, and the first five hold at most five usable ones.
                checks["pagination_pass"] = (new == ids[len(ids) - len(new):] and read - 5 <= more <= min(5, total - 5)
                                             and more - len(new) <= read - len(ids))  # Page 2 cannot leave out more of them.
            else:
                checks["pagination_pass"] = not set(new) & set(ids) and (read, more) == (10, min(10, total - 10))
        else:
            run["pagination_note"] = "The search found too few records for a second page."

        if campus.get("landing_needs_a_person"):
            raise Stop("landing page not opened: " + campus["landing_needs_a_person"])
        titles = page_titles(landing(network, record["url"]))
        checks["public_landing_title_match"] = any(" " + plain(record["title"]) + " " in " " + t + " " for t in titles)
        if not checks["public_landing_title_match"]:
            run["landing_titles"] = titles[:5]
            network.rest()  # It may be a check for robots.
        del run["stopped"]
    except Stop as stop:
        run["stopped"] = core.clean(str(stop), 300)
    except Exception as error:
        run["stopped"] = reason(error)
    finally:
        core.fetch = original
    run.update(finished_utc=utc(network.now()), qualified=all(checks.values()))
    if network.run:  # A run that sent nothing has no result, and the last one stays on file.
        network.save()
    network.past, network.run = network.past + network.run, []
    return run


def line(campus, run):
    if not run or not run["requests"]:
        why = run["stopped"] if run else campus.get("hold") or campus.get("blocked")
        state = "not run" + (". " + why if why else "")
    else:
        missing = [c for c in CHECKS if not run["checks"][c]]
        state = ("PASS " if run["qualified"] else "no pass ") + run["finished_utc"] + (
            "" if run["qualified"] else " missing " + ", ".join(missing) + (" (" + run["stopped"] + ")" if run.get("stopped") else ""))
    return campus["key"] + "  " + campus["school"] + " (" + campus["repository"] + "): " + state


def main():
    parser = argparse.ArgumentParser(description="Live acceptance of R1 recovery Finders.")
    parser.add_argument("campus", nargs="*", help="three-digit campus keys")
    parser.add_argument("--wait", action="store_true", help="wait until the limits allow each campus")
    parser.add_argument("--robots", action="store_true", help="read robots.txt first and keep to it")
    args = parser.parse_args()
    if not args.campus:
        for campus in finders.campuses():  # A run of an earlier Finder says nothing about this one.
            own = [run for run in runs(campus["key"]) if run["finder"] == campus["id"]]
            old = own and own[-1].get("fingerprint") != fingerprint(campus)
            print(line(campus, own[-1] if own else None) + (" with an earlier version" if old else "") + (
                ". On hold: " + campus["hold"] if own and campus.get("hold") else ", so check it again" if old else ""))
        return 0
    import fcntl
    os.makedirs(RECEIPTS, exist_ok=True)
    lock = os.open(RECEIPTS, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Another live check is running. Two at once cannot see each other's requests.")
    unknown = sorted(set(args.campus) - {c["key"] for c in finders.campuses()})
    if unknown:  # Before the first request.
        parser.error("unknown campus " + ", ".join(unknown) + ". Run this without a campus to list them.")
    network, passed = Network(), 0
    for key in args.campus:
        while True:
            campus = {c["key"]: c for c in finders.campuses()}[key]  # A hold may have been added during a wait.
            if campus.get("hold") or campus.get("blocked"):
                print(key + "  skipped: " + (campus.get("hold") or campus.get("blocked")), flush=True)
                break
            try:
                closed = args.robots and read_rules(campus, network)
                if closed:
                    print(key + "  not run: " + closed, flush=True)
                    break
                run = check(campus, network)
            except Later as later:  # Nothing was sent, or only the request for robots.txt.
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
