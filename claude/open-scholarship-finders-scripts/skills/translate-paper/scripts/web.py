"""Answer JSON requests by reading public records from fixed sites. Python standard library only.

Skills that look something up share this file. scripts/claude_bundle.py copies it from trace-us-funding.
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

AGENT = "OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)"
LARGEST, MAX_INPUT, MAX_REQUESTS = 8 * 1024 * 1024, 262144, 10
PAUSE = 1.1  # Seconds between two requests to one site.
TIME_LIMIT = 80  # Seconds. No request starts after this, because Claude's shell stops a command after 120.
started, last, limited = time.monotonic(), {}, {}


class Problem(Exception):
    """Why something was not looked up, in words for the user."""


class Missing(Problem):
    """The site has no such record."""


class Fixed(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect, so that a request never reaches another site."""

    def redirect_request(self, *_args):
        return None


OPENER = urllib.request.build_opener(Fixed)


def read(url):
    """The body of one public record, as bytes."""
    host = urllib.parse.urlsplit(url).netloc
    if host in limited:
        raise Problem(f"Not sent. {host} asked for a pause earlier in this run.")
    if time.monotonic() - started > TIME_LIMIT:
        raise Problem("Not sent. This run took too long, so ask again for this one.")
    time.sleep(max(0, last.get(host, -PAUSE) + PAUSE - time.monotonic()))
    try:
        with OPENER.open(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=30) as reply:
            body = reply.read(LARGEST + 1)
    except urllib.error.HTTPError as problem:
        if problem.code == 404:
            raise Missing(f"{host} has no such record.") from None
        if problem.code in (429, 503):
            limited[host] = problem.headers.get("retry-after")
            wait = f" Try again after {limited[host]} (seconds, or the date given)." if limited[host] else ""
            raise Problem(f"{host} is limiting requests. Stop using it for now.{wait}") from None
        raise Problem(f"{host} refused the request (HTTP {problem.code}). Nothing was confirmed.") from None
    except OSError:
        raise Problem(f"{host} could not be reached. If this is Claude chat or Cowork, the site has to be allowed under "
                      "Settings > Capabilities. Nothing was confirmed.") from None
    finally:
        last[host] = time.monotonic()
    if len(body) > LARGEST:
        raise Problem(f"The answer from {host} is over 8 MB, so it was not read.")
    return body


def read_json(url, **query):
    host = urllib.parse.urlsplit(url).netloc
    try:
        found = json.loads(read(url + "?" + urllib.parse.urlencode(query, safe=":|,") if query else url))
    except (ValueError, RecursionError):
        found = None
    if not isinstance(found, dict):
        raise Problem(f"{host} sent something other than a record. Nothing was confirmed.")
    return found


def take(request, required=(), optional=()):
    """Check that a request has the fields its action needs, and no others."""
    extra = set(request) - {"action", *required, *optional}
    absent = [name for name in required if request.get(name) in (None, "")]
    if extra or absent:
        fields = ", ".join([*required, *(name + " (optional)" for name in optional)]) or "no other fields"
        raise Problem(f"This action takes {fields}.")


def text(value, name, longest=300):
    if not isinstance(value, str) or not value.strip() or len(value) > longest:
        raise Problem(f"{name} has to be text of up to {longest} characters.")
    return " ".join(value.split())


def whole(value, name, lowest, highest):
    if isinstance(value, bool) or not isinstance(value, int) or not lowest <= value <= highest:
        raise Problem(f"{name} has to be a whole number from {lowest} to {highest}.")
    return value


def main(actions):
    """Read one request, or a list of them, on standard input and print the results as JSON."""
    results = []
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise Problem("The input is over 256 KB. Send less at a time.")
        try:
            requests = json.loads(raw)
        except (ValueError, RecursionError):
            raise Problem("The input is not JSON.") from None
        requests = requests if isinstance(requests, list) else [requests]
        if not 1 <= len(requests) <= MAX_REQUESTS:
            raise Problem(f"Send 1 to {MAX_REQUESTS} requests at a time.")
        for request in requests:
            action = request.get("action") if isinstance(request, dict) else None
            results.append({"action": action})
            try:
                if not isinstance(action, str) or action not in actions:
                    raise Problem("Each request is a JSON object with one of these actions: " + ", ".join(actions) + ".")
                results[-1]["result"] = actions[action](request)
            except Problem as problem:
                results[-1]["error"] = str(problem)
            except Exception as problem:  # One broken lookup must not lose the other results.
                results[-1]["error"] = f"This script could not finish the lookup ({type(problem).__name__}). Nothing was confirmed."
    except Problem as problem:
        results = [{"error": str(problem)}]
    checked = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    output = json.dumps({"checkedAt": checked, "results": results}, ensure_ascii=False)
    sys.stdout.buffer.write((output + "\n").encode("utf-8", "replace"))
    return 2 if any("error" in r for r in results) else 0
