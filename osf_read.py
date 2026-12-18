"""Read public OSF metadata as JSON. Never download files or change records."""
import argparse
import json
import re
import sys
import time
from urllib.request import BaseHandler

import osf_api as api

MAX_PAGES = 8


class _Pace(BaseHandler):
    """Space HTTPS request starts by at least one second in this CLI process."""
    last = float("-inf")

    def https_request(self, request):
        delay = self.last + 1.0 - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        self.last = time.monotonic()
        return request


def locate(kind, identifier, path, max_pages=MAX_PAGES):
    """Find the first exact, case-sensitive OSF Storage path. One shared budget across folders."""
    if type(max_pages) is not int or not 1 <= max_pages <= MAX_PAGES:
        raise api.OSFError("Page budget must be an integer from 1 to 8.")
    parts = path.split("/") if isinstance(path, str) else []
    if (not parts or not path.isprintable() or "\\" in path or re.match(r"^[A-Za-z]:", path)
            or any(name in {"", ".", ".."} or len(name) > 512 for name in parts)):
        raise api.OSFError("Use an exact relative path such as code/model.py.")
    folder = None
    used = 0
    for depth, name in enumerate(parts):
        page = 1
        omitted = 0
        seen = set()
        total = None
        final = depth == len(parts) - 1
        while True:
            if used == max_pages:
                return {"status": "incomplete", "reason": "page_limit", "pages": used}
            listing = api.files(kind, identifier, limit=10, page=page, folder_id=folder)
            used += 1
            # Keep the same resolved preprint version even if a new version appears.
            identifier = listing["id"]
            omitted += listing["omitted"]
            if page == 1:
                total = listing["total"]
            if listing["total"] != total:
                return {"status": "incomplete", "reason": "changed_total", "pages": used}
            for entry in listing["results"]:
                if entry["id"] in seen:
                    return {"status": "incomplete", "reason": "duplicate_id", "pages": used}
                seen.add(entry["id"])
            match = next((entry for entry in listing["results"]
                          if entry["name"] == name and (final or entry["kind"] == "folder")), None)
            if match:
                if final:
                    return {"status": "found", "pages": used, "id": identifier, "entry": match}
                folder = match["id"]
                break
            if listing["next_page"] is not None:
                page += 1
                continue
            if omitted:
                return {"status": "incomplete", "reason": "omitted_rows", "pages": used}
            if total != len(seen):
                return {"status": "incomplete", "reason": "unconfirmed_total", "pages": used}
            return {"status": "missing", "pages": used}


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("fetch", "Read a public record."),
        ("study", "Read a record plus first pages of credits and files."),
        ("search", "Search public record titles."),
        ("contributors", "List one page of contributors."),
        ("files", "List one page of OSF Storage metadata."),
        ("locate", "Find one exact relative OSF Storage path. Up to two GETs per page."),
    ]:
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.add_argument("kind", choices=("project", "registration", "preprint"))
        if name == "search":
            sub.add_argument("query", help="Public title keywords only")
            sub.add_argument("--compact", action="store_true", help="Request fewer fields for registrations")
        else:
            sub.add_argument("identifier", help="OSF ID or public OSF URL without a query or fragment")
        if name in {"search", "contributors", "files", "study"}:
            sub.add_argument("--limit", type=int, default={"search": 5, "study": 3}.get(name, 10),
                             help="Results per page, 1 to 10")
            if name != "study":
                sub.add_argument("--page", type=int, default=1, help="Page number, 1 to 1000")
        if name == "files":
            sub.add_argument("--folder-id", help="Folder ID from a previous listing")
        if name == "locate":
            sub.add_argument("path", help="Case-sensitive, relative to storage root")
            sub.add_argument("--max-pages", type=int, default=MAX_PAGES, help="Total pages across folders, 1 to 8")
    return vars(parser.parse_args(argv))


def main(argv=None):
    options = arguments(argv)
    command = options.pop("command")
    operations = {"fetch": api.fetch, "study": api.study, "search": api.search,
                  "contributors": api.contributors, "files": api.files, "locate": locate}
    try:
        result = operations[command](**options)
    except api.OSFError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return {"missing": 1, "incomplete": 3}.get(result.get("status"), 0)


if __name__ == "__main__":
    api._http.add_handler(_Pace())
    sys.exit(main())
