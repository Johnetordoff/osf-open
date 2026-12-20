#!/usr/bin/env python3
"""Run a known-record check on one to four public R1 Finder campuses."""
import argparse
import datetime
import json
import re
from http.client import HTTPException
from urllib import error, parse, request

ENDPOINT = "https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp"
LANGUAGES = ("ar", "zh", "en", "fr", "ru", "es")


class CheckError(Exception):
    """Only fixed local messages should reach the console."""


class Cooldown(CheckError):
    pass


def require(condition, code):
    if not condition:
        raise CheckError(code)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(opener, sequence, tool, **arguments):
    payload = {"jsonrpc": "2.0", "method": "tools/call", "id": sequence,
               "params": {"name": tool, "arguments": arguments}}
    req = request.Request(ENDPOINT, json.dumps(payload).encode(), headers={
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "MCP-Protocol-Version": "2025-06-18",
        "X-Finder-Test": "on-demand",
    })
    try:
        with opener.open(req, timeout=30) as response:
            require(response.status == 200 and response.url == ENDPOINT, "wrong-response")
            body = response.read(2_000_001)
    except error.HTTPError as exc:
        if exc.code in (429, 503) or (exc.headers and exc.headers.get("Retry-After")):
            raise Cooldown("provider-hold") from None
        raise CheckError("http-error") from None
    require(len(body) <= 2_000_000, "oversized-response")
    rpc = json.loads(body)
    require(rpc["jsonrpc"] == "2.0" and rpc["id"] == sequence and "error" not in rpc, "rpc-error")
    result = rpc["result"]
    data = result["structuredContent"]
    if data.get("error") in ("limit", "cooldown", "hold") or data.get("cooldown") or data.get("retryAfter"):
        raise Cooldown("provider-hold")
    require(not result.get("isError") and not data.get("error"), "tool-error")
    require(data["language"] == arguments["language"], "wrong-language")
    return data


def check(opener, key, language, target):
    directory = call(opener, 1, "r1_campuses", name=key, language=language)
    require(directory["total"] == 1 and len(directory["campuses"]) == 1, "ambiguous-campus")
    campus = directory["campuses"][0]
    require(campus["key"] == key and campus["name"].strip(), "wrong-campus")
    sample = campus["example"]
    doi, ror = sample["doi"], sample["ror"]
    require(re.fullmatch(r"10\.\d{4,9}/[^\s?#]+", doi) and ror in campus["organizations"]
            and 0 < len(sample["query"].strip()) <= 140, "invalid-example")

    def validate(item):
        require(item["source"] == "DataCite" and item["campusKeys"] == [key]
                and item["campuses"] == [campus["name"]], "campus-mismatch")
        require(item["organizationIDs"] and set(item["organizationIDs"]) <= set(campus["organizations"]),
                "affiliation-mismatch")
        expected = "https://doi.org/" + parse.quote(item["doi"], safe="/!~*'()")
        require(item["id"] == "dc:" + item["doi"] and item["title"].strip() and item["url"] == expected,
                "invalid-citation")

    search = call(opener, 2, "r1_search", query=sample["query"], source="dc",
                  campuses=[key], limit=4, language=language)
    require(search["requested"] == search["queried"] == 1 and not search["partial"]
            and not search["failed"], "partial-search")
    hits = search["records"]
    require(1 <= len(hits) <= 4, "unexpected-result-count")
    for row in hits:
        validate(row)
    matches = [r for r in hits if r["doi"].lower() == doi.lower()]
    require(len(matches) == 1 and ror in matches[0]["organizationIDs"], "example-missing")
    hit = matches[0]

    detail = call(opener, 3, "r1_record", id=hit["id"], campuses=[key], language=language, target=target)
    record = detail["record"]
    validate(record)
    require(all(record[k] == hit[k] for k in ("id", "title", "doi", "url", "organizationIDs")),
            "record-changed")
    packet = detail["translation"]
    fields = ["title", "abstract"] if record.get("abstract") else ["title"]
    require(packet["schema"] == "r1-finder-translation/1" and packet["target"] == target
            and packet["prompt"].strip() and packet["fields"] == fields, "wrong-handoff")
    preserved = ("id", "doi", "url", "title", "authors", "organizationIDs", "campuses",
                 "campusKeys", "abstract", "license", "language", "version")
    require(all(packet["original"].get(k) == record.get(k) for k in preserved), "handoff-changed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campuses", nargs="+", metavar="NNN", help="Three-digit campus key, 001 through 187")
    parser.add_argument("--language", choices=LANGUAGES, default="en")
    parser.add_argument("--target", choices=LANGUAGES, default="es")
    args = parser.parse_args(argv)
    keys = args.campuses
    if (len(keys) > 4 or len(set(keys)) != len(keys)
            or any(not re.fullmatch(r"[0-9]{3}", key) or not 1 <= int(key) <= 187 for key in keys)):
        parser.error("Use one to four different campus keys between 001 and 187.")
    opener = request.build_opener(NoRedirect)
    for key in keys:
        status, reason, rc = "pass", "ok", 0
        try:
            check(opener, key, args.language, args.target)
        except Cooldown as exc:
            status, reason, rc = "cooldown", str(exc), 3
        except CheckError as exc:
            status, reason, rc = "fail", str(exc), 1
        except (OSError, HTTPException):
            status, reason, rc = "fail", "transport-error", 1
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
            status, reason, rc = "fail", "malformed-response", 1
        print(json.dumps(dict(campus=key, status=status, reason=reason, language=args.language,
                              target=args.target, utc=datetime.datetime.now(datetime.timezone.utc).isoformat())),
              flush=True)
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
