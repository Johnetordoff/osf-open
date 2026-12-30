#!/usr/bin/env python3
"""Search public research sources, then check, cite or compare a record.

Reads one JSON request, or a list of up to ten, on standard input and prints JSON. Python standard library
only. Every request goes to one Finder in finders/, which checks it and contacts only its own fixed site.
Nothing is saved, except when some university sites were last asked, so that their limits hold in the next run too.
"""
import json
import sys

if sys.version_info < (3, 10):
    print(json.dumps({"results": [{"error": "These scripts need Python 3.10 or newer. Nothing was looked up."}]}))
    sys.exit(2)

import asyncio  # noqa: E402
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import inspect  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402
import unicodedata  # noqa: E402
import urllib.parse  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves this folder out.
import bundle_text  # noqa: E402,F401
import finder_core  # noqa: E402
from affiliation import affiliation_provider  # noqa: E402
from lookup import lookup_options  # noqa: E402

MAX_INPUT, MAX_REQUESTS = 65536, 10
PAUSE = 1.1  # Seconds between requests of two Finders to one site. Each Finder spaces its own.
TIME_LIMIT = 80  # Seconds. No lookup starts after this, because Claude's shell stops a command after 120.
MINUTE = 60000  # Milliseconds.
KNOWN = json.loads((HERE.parent / "data/sources.json").read_text(encoding="utf-8"))
SOURCES = {s["key"]: {"finder": "directory", "id": "DOI, or the id that a search returned", **s} for s in KNOWN["sources"]}
UNIVERSITIES = {"r1/" + slug: dict(key="r1/" + slug, name=name, rors=rors, finder="affiliation", host="api.datacite.org",
                                   holds="Datasets, software and other DOIs that list this university as an author affiliation",
                                   id="DOI")
                for slug, name, rors in KNOWN["universities"]}
# The tool of the Finder that answers each action. Finders not listed here name a tool KEY_action.
TOOLS = {
    "zenodo": {"search": "search_zenodo", "record": "inspect_zenodo_record", "cite": "cite_zenodo_record",
               "brief": "research_brief_zenodo", "compare": "compare_zenodo_records", "draft": "edit_draft_zenodo"},
    "internet_archive": {"search": "archive_search", "record": "archive_inspect", "files": "archive_files",
                         "compare": "archive_compare", "verify": "archive_verify_file"},
    "directory": {"search": "university_search", "record": "university_record"},
}
CITING = ("arxiv", "figshare", "dryad", "harvard_dataverse", "mendeley_data", "pangaea", "affiliation")
ROUTES = {"OpenAlex": "api.openalex.org", "OpenAIRE": "api.openaire.eu", "DataCite": "api.datacite.org"}
PUBLISHED_ID = re.compile(r"\s*(?:(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.[0-9]{4,9}/[^\s?#%]{1,280})|(PMC[0-9]{1,9}))\s*", re.I)


class Problem(Exception):
    """A request that was not sent, with the reason."""


# --- Sources ------------------------------------------------------------------------
@lru_cache(maxsize=None)
def finder(name):
    spec = importlib.util.spec_from_file_location("finder_" + name, HERE / "finders" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def listed(row):
    """A repository in the directory, described like the named sources."""
    return dict(key=row["id"], name=row["name"], finder="directory", repository=row["id"], host=ROUTES.get(row["route"]))


def resolve(name):
    """Find a source by its key, a repository ID or the name of its own plugin."""
    if not isinstance(name, str) or not name.strip():
        raise Problem("Name a source. List them with the action sources.")
    key = name.strip()
    short = key.lower().removeprefix("finder-for-")
    if short in ("osf", "osf-preprints", "osf-registrations", "osf-projects"):
        raise Problem("The review-osf-study skill searches OSF. This script does not.")
    found = SOURCES.get(short) or UNIVERSITIES.get(short)
    repository = found["repository"] if found and "repository" in found else KNOWN["aliases"].get(key.lower(), key)
    if found and "repository" not in found:
        return found
    row = finder("directory").SOURCES.get(repository)
    if not row:
        raise Problem("No source has the key " + json.dumps(key[:80]) + ". Look it up with the action sources.")
    if row["route"] not in ROUTES:
        raise Problem("This repository is listed only. It has no search here, so use its own site: " + row["url"])
    return dict(listed(row), **{k: found[k] for k in ("key", "name") if found})


def actions(source):
    """Map each action this source supports to its Finder's tool."""
    kind = source["finder"]
    if kind in TOOLS:
        return TOOLS[kind]
    prefix = "r1" if kind == "affiliation" else source.get("tool", source["key"].replace("-", "_"))
    supported = {"search": "search", "record": "record"}
    if kind in CITING:
        supported.update(cite="cite", compare="compare", draft="edit_draft")
    return {action: prefix + "_" + tool for action, tool in supported.items()}


def fold(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c if c.isalnum() else " " for c in text if not unicodedata.combining(c)).split())


def describe(source):
    return {"source": source["key"], **{k: source[k] for k in ("name", "holds", "id")}, "actions": list(actions(source))}


def find_sources(request):
    """Look up sources by name. This stays on the device."""
    query = request.get("query", "")
    if not isinstance(query, str) or set(request) - {"query", "country", "page"}:
        raise Problem("Use query, and optionally a two-letter country and a page, to look up a source.")
    if not query.strip():
        if request.keys() - {"query"}:
            raise Problem("Add a query, such as the name of a university, to the country or page.")
        return {"sources": [describe(s) for s in SOURCES.values()],
                "more": "Give a query to look up 187 U.S. universities and more than 15,000 repositories by name."}
    words = set(fold(query).split())

    def matches(*texts):
        return bool(words) and words <= set(fold(" ".join(texts)).split())
    directory = finder("directory")
    tool = next(t for t in directory.TOOLS if t["name"] == "find_repositories")
    try:
        found = directory.call(tool, request)
    except directory.Fail:
        raise Problem("Use a short public name, a two-letter country code and a page number.") from None
    return {"sources": [describe(s) for s in SOURCES.values() if matches(s["key"], s["name"], s["holds"])],
            "universities": [{"source": u["key"], "name": u["name"], "holds": u["holds"]}
                             for u in UNIVERSITIES.values() if matches(u["name"])][:10],
            "repositories": [{"source": r["id"], "name": r["name"], "institution": r["institution"], "country": r["country"],
                              "url": r["url"], "searchable": r["route"] in ROUTES} for r in found["results"]],
            "page": found["page"], "totalRepositories": found["total"], "hasMore": found["hasMore"]}


# --- Requests -----------------------------------------------------------------------
def prepare(request):
    """Turn one request into the source, its tool and the arguments that tool takes."""
    if not isinstance(request, dict):
        raise Problem("Each request is a JSON object with an action.")
    given = {k: v for k, v in request.items() if k not in ("action", "source")}
    source, action = resolve(request.get("source")), request.get("action")
    supported = actions(source)
    if not isinstance(action, str) or action not in supported:
        raise Problem(source["name"] + " supports these actions: " + ", ".join(supported) + ".")
    limit = given.get("limit")
    if source["finder"] == "zenodo" and "id" in given:
        given["record"] = given.pop("id")
    elif source["finder"] == "internet_archive":
        renamed = {"id": "identifier", **({"kind": "source"} if action == "files" else {})}
        given = {renamed.get(k, k): v for k, v in given.items()}
    elif source["finder"] == "agencies" and isinstance(limit, int):  # These take 5 or 10.
        given["limit"] = 5 if limit <= 5 else 10
    elif source["finder"] == "directory":
        given["source"] = source["repository"]
        if given.pop("page", 1) != 1:
            raise Problem(source["name"] + " has one page of up to 10 records here. Use narrower keywords instead.")
    return source, supported[action], given


def next_turn(file, host, pause):
    """How long to wait for a site that asks for a long pause between requests, in milliseconds.
    A run can end before the pause does, so a file tells the next one. Without the file, wait the whole pause."""
    import sqlite3  # Only these sites need it, and a small Python may lack it.
    try:
        with contextlib.closing(sqlite3.connect(file, timeout=5)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS pauses(host TEXT PRIMARY KEY, free INTEGER)")
            db.execute("BEGIN IMMEDIATE")
            now = finder_core.now_ms()
            free = db.execute("SELECT max(free) FROM pauses WHERE host = ?", (host,)).fetchone()[0] or 0
            start = max(now, min(free, now + MINUTE))  # The clock may have been set back.
            db.execute("REPLACE INTO pauses VALUES(?, ?)", (host, start + pause))
        return start - now
    except (OSError, sqlite3.Error):
        return pause


@lru_cache(maxsize=None)
def campus(tool):
    """The Finder that asks one university's own repository or library catalog, and its dispatcher.
    It gives the shared core another client name and fetch, so each of these gets a copy of the core."""
    shared = sys.modules.pop("finder_core")
    try:
        module = finder.__wrapped__("campus")
    finally:
        sys.modules["finder_core"] = shared
    settings = next(c for c in module.campuses() if c["id"] == tool)
    server, take = module.options(settings), module.take_turn

    def take_turn(host, limited=0, rest_until=None):
        """The Finder counts turns in a file where a site limits them. Other pauses it only remembers while it runs."""
        wait = take(host, limited, rest_until)
        return wait if limited or rest_until or "interval" not in settings else next_turn(module.TURNS, host, settings["interval"])
    module.take_turn = take_turn
    module.core.fetch = module.watched(module.core.fetch, server["client"])
    return module, module.core.dispatcher(server)


@lru_cache(maxsize=None)
def dispatcher(key):
    """The function of the source's Finder that answers one tool call."""
    source = resolve(key)
    kind = source["finder"]
    if kind == "affiliation":
        school = source["name"]
        return finder_core.dispatcher(finder_core.repository_options(affiliation_provider(
            key="r1", name=school, institution=school, rors=source["rors"], idHelpValues={"school": school},
            idHelp="A DOI or doi.org link for a record that lists {school}'s ROR ID.")))
    if kind == "campus":
        return campus(source["tool"])[1]
    module = finder(kind)
    if kind == "agencies":
        return module.Finder(source["key"]).dispatch
    if hasattr(module, "dispatch"):  # Zenodo, the directory and three university servers.
        return module.dispatch
    if hasattr(module, "OPTIONS"):
        return finder_core.dispatcher(module.OPTIONS)
    provider = module.PROVIDERS[source["key"]] if hasattr(module, "PROVIDERS") else module.PROVIDER
    return finder_core.dispatcher(finder_core.repository_options(provider) if kind in CITING else lookup_options(provider, "1"))


class Turns:
    """What this run sent to each site. A Finder does not know what another Finder sent to the same site."""

    def __init__(self):
        self.watched, self.sent, self.last, self.limited = set(), {}, {}, {}

    def watch(self, module):
        """Note when each request leaves, and which site asked for a pause, so that no other request goes there."""
        if module in self.watched or not hasattr(module, "fetch"):
            return
        self.watched.add(module)
        original = module.fetch

        def fetch(url, *args, **kwargs):
            host = urllib.parse.urlsplit(url).netloc
            self.sent.setdefault(host, []).append(time.monotonic())
            response = original(url, *args, **kwargs)
            if response.status in (429, 503):
                self.limited[host] = response.headers.get("retry-after")
            return response
        module.fetch = fetch

    async def take(self, host, dispatch):
        """Wait until the site is free, if its last request came from another Finder."""
        if self.last.get(host, dispatch) is not dispatch:
            free = 0
            for at in self.sent.get(host, ()):  # Two requests of one Finder may leave together, and both count.
                free = max(free, at) + PAUSE
            await asyncio.sleep(max(0, free - time.monotonic()))
        self.last[host] = dispatch


def openalex_id(doi, pmc):
    """OpenAlex's own ID for a DOI or PMC number, so that a person can check a record without searching first."""
    directory = finder("directory")
    name = urllib.parse.quote("doi:" + doi if doi else "pmcid:" + pmc.upper(), safe=":/")
    try:
        return str(directory.READ.read("OpenAlex", directory.ALEX + "/" + name + "?select=id")["id"]).rsplit("/", 1)[-1]
    except directory.Fail as problem:
        raise Problem(directory.FAILURE[problem.code]) from None


async def ask(source, tool, arguments, turns):
    dispatch, given = dispatcher(source["key"]), arguments.get("id")
    if source["finder"] == "campus":
        turns.watch(campus(source["tool"])[0].core)
    published = PUBLISHED_ID.fullmatch(given) if source["host"] == ROUTES["OpenAlex"] and isinstance(given, str) else None
    if published:
        directory = finder("directory")
        turns.watch(directory)
        await turns.take(source["host"], directory.dispatch)
        arguments = dict(arguments, id=await asyncio.to_thread(openalex_id, *published.groups()))
    await turns.take(source["host"], dispatch)
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    reply = await (dispatch(message) if inspect.iscoroutinefunction(dispatch) else asyncio.to_thread(dispatch, message))
    if "error" in reply:
        raise Problem(reply["error"]["message"])
    result = reply["result"]
    if result.get("isError"):
        raise Problem(result["content"][0]["text"])
    found = result["structuredContent"]
    counted = found.get("reportedTotal") or 0
    if found.get("count") == 0 and counted > (found["page"] - 1) * found["limit"]:  # DataCite does this under load.
        raise Problem(f"{source['name']} counted {counted} matches but sent none of them. This is not an empty result. Try again.")
    return found


async def answer(requests):
    """Send requests to different sites together, and to one site one at a time."""
    results, queues, turns, started = [], {}, Turns(), time.monotonic()
    for request in requests:
        result = {k: request.get(k) for k in ("action", "source")} if isinstance(request, dict) else {}
        results.append(result)
        try:
            if result.get("action") == "sources":
                result["result"] = find_sources({k: v for k, v in request.items() if k != "action"})
                del result["source"]
            else:
                work = prepare(request)
                queues.setdefault(work[0]["host"], []).append((result, work))
        except Problem as problem:
            result["error"] = str(problem)
    turns.watch(finder_core)
    for source, _, _ in (work for queue in queues.values() for _, work in queue):
        if source["finder"] not in ("affiliation", "campus"):  # Zenodo's fetch calls the shared one. Noting it twice does no harm.
            turns.watch(finder(source["finder"]))

    async def work_through(host, queue):
        for result, (source, tool, arguments) in queue:
            if host in turns.limited:
                result["error"] = "Not sent. " + host + " asked for a pause earlier in this run."
            elif time.monotonic() - started > TIME_LIMIT:
                result["error"] = "Not sent. This run took too long, so ask again for this one."
            else:
                try:
                    result["result"] = await ask(source, tool, arguments, turns)
                except Problem as problem:
                    result["error"] = str(problem)
                except Exception as problem:  # One broken lookup must not lose the other results.
                    result["error"] = "This script could not finish the lookup (" + type(problem).__name__ + "). No record was confirmed."
            if host in turns.limited and "error" in result:
                result["retryAfter"] = turns.limited[host]  # As the site gave it, in seconds or as a date.
    await asyncio.gather(*(work_through(*item) for item in queues.items()))
    return results


def read_requests(raw):
    if len(raw) > MAX_INPUT:
        raise Problem("The input is over 64 KB. Send fewer requests.")
    try:
        requests = json.loads(raw)
    except (ValueError, RecursionError):
        raise Problem("The input is not JSON.") from None
    spread = []
    for request in requests if isinstance(requests, list) else [requests]:
        chosen = request.get("source") if isinstance(request, dict) else None
        spread += [dict(request, source=one) for one in chosen] if isinstance(chosen, list) else [request]
    if not 1 <= len(spread) <= MAX_REQUESTS:
        raise Problem("Send 1 to 10 requests at a time. A list of sources counts once for each source.")
    return spread


def main():
    try:
        results = asyncio.run(answer(read_requests(sys.stdin.buffer.read(MAX_INPUT + 1))))
    except Problem as problem:
        results = [{"error": str(problem)}]
    checked = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sys.stdout.buffer.write((finder_core.to_json({"checkedAt": checked, "results": results}) + "\n").encode("utf-8", "replace"))
    return 2 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
