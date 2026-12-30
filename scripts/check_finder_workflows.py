"""Exercise documented public research workflows against deterministic provider fixtures."""
import concurrent.futures
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = {
    "harvard-dataverse": ("elections", "10.7910/DVN/TJCLKP", "10.7910/DVN/TEST2"),
    "figshare": ("urban heat", "7504448.v3", "7504448.v2"),
    "dryad": ("forest ecology", "10.5061/dryad.j1fd7", "10.5061/dryad.test2"),
    "pangaea": ("sea surface temperature", "10.1594/PANGAEA.865017", "10.1594/PANGAEA.52349"),
    "mendeley-data": ("wind speed", "10.17632/by74pydg42.1", "10.17632/scz6zzcwn3.2"),
    "zenodo": ("coastal erosion", "10916799", "8347255"),
}
# Milliseconds between two requests, where not 1100. Dryad allows fewer a minute. Finder for Zenodo keeps no interval.
INTERVALS = {"dryad": 2200, "zenodo": 0}


def check(name):
    query, first, second = CASES[name]
    root = ROOT / "plugins" / ("finder-for-" + name)
    key = name.replace("-", "_")
    zen = name == "zenodo"
    search = "search_zenodo" if zen else key + "_search"
    record = "inspect_zenodo_record" if zen else key + "_record"
    cite = "cite_zenodo_record" if zen else key + "_cite"
    compare = "compare_zenodo_records" if zen else key + "_compare"
    record_key = "record" if zen else "id"
    edit = "edit_draft_zenodo" if zen else key + "_edit_draft"
    calls = []

    def add(label, tool, args, expect="ok"):
        calls.append((label, tool, args, expect))

    query_args = {"query": query, "limit": 3, "page": 1}
    if zen:
        query_args.update(type="dataset", sort="mostrecent", all_versions=True)
    add("search", search, query_args)
    add("page 2", search, dict(query_args, page=2))
    add("inspect", record, {record_key: first})
    if not zen:
        add("citation", cite, {record_key: first, "format": "json"})
    for fmt in ("apa", "bibtex", "ris"):
        add(fmt, cite, {record_key: first, "format": fmt})
    if zen:
        add("brief", "research_brief_zenodo", {"record": first})
    add("compare", compare, {"first": first, "second": second})
    add("same", compare, {"first": first, "second": first})
    add("edit", edit, {record_key: first, "changes": {"title": "Proposed title", "publicationDate": "2024-04-05", "creators": ["Draft Author"], "notes": "Public fixture note"}})
    add("reset", edit, {record_key: first, "changes": {}})
    add("source unchanged", record, {record_key: first})
    add("refresh", record, {record_key: first, "refresh": True})
    add("immutable DOI", edit, {record_key: first, "changes": {"doi": "10.0000/changed"}}, "error")
    add("invalid draft date", edit, {record_key: first, "changes": {"publicationDate": "2024-02-30"}}, "error")
    add("private draft", edit, {record_key: first, "changes": {"notes": "token: secret"}}, "error")
    add("invalid refresh", record, {record_key: first, "refresh": "true"}, "error")
    add("invalid format", cite, {record_key: first, "format": "executable"}, "error")
    add("invalid second", compare, {"first": first, "second": "?"}, "error")
    add("private query", search, {"query": "https://example.invalid/?token=secret"}, "error")
    add("leading whitespace credential", search, {"query": "  Bearer fixture-only"}, "error")
    add("view-only token", search, {"query": "view_only=fixture-only"}, "error")
    if name == "figshare":
        add("ambiguous article link", record, {"id": "https://figshare.com/articles/dataset/7504448/3"}, "error")
    elif name == "pangaea":
        add("empty quoted title", search, {"query": '""'}, "error")
    add("invalid paging", search, {"query": query, "limit": 11}, "error")
    add("unknown action", "delete_record", {}, "rpc_error")
    add("rate limit", search, {"query": "rate limit test"}, "error")
    add("cooldown", search, {"query": query}, "error")
    add("no cached bypass", record, {record_key: first}, "error")

    env = dict(os.environ, FINDER_RECEIPT="1")
    frames = [{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}]
    for i, (_, tool, args, _) in enumerate(calls, 2):
        frames.append({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": tool, "arguments": args}})
    # Each step depends on the last (cache, refresh, cooldown), so wait for its reply.
    command = [sys.executable, "-I", "-B", str(ROOT / "scripts/finder_fixture.py"), "runtime.py"]
    with subprocess.Popen(command, cwd=root, text=True, env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as run:
        timer = threading.Timer(45, run.kill)
        timer.start()
        result = []
        for frame in frames:
            run.stdin.write(json.dumps(frame) + "\n")
            run.stdin.flush()
            result.append(json.loads(run.stdout.readline()))
        extra, errors = run.communicate()
        timer.cancel()
    assert run.returncode == 0 and not extra, (name, errors)
    assert len(result) == len(frames), (name, "response count")
    inventory = result[0]["result"]["tools"]
    returned = {t["name"] for t in inventory}
    assert set([search, record, cite, compare, edit]) <= returned
    assert all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in inventory)
    out = {}
    for i, ((label, _, _, expect), msg) in enumerate(zip(calls, result[1:]), 2):
        assert msg["id"] == i, (name, label)
        if expect == "rpc_error":
            assert msg["error"]["code"] == -32602, (name, label, msg)
        elif expect == "error":
            assert msg["result"]["isError"], (name, label, msg)
        else:
            assert not msg["result"].get("isError"), (name, label, msg)
            out[label] = msg["result"]["structuredContent"]
    first_hit = out["search"]["records"][0]
    assert first_hit["title"] == "Test citation"
    page = out["page 2"]
    assert page["page"] == 2 and page["limit"] == 3
    assert page["count"] == len(page["records"]) == 1 and page["omittedCount"] == 1, (name, page)
    assert page["warnings"] and "Excluded fixture" not in json.dumps(page)
    assert page["records"][0]["title"] == "Second fixture citation"
    assert page["records"][0]["id"] != first_hit["id"]
    r = out["inspect"]["record"]
    assert r["title"] == "Test citation"
    if name == "harvard-dataverse":
        assert r["version"] == "5.0" and r["files"][0]["restricted"] is False
        assert r["license"] == "CC0" and r["terms"] == "Verify reuse terms"
    elif name == "figshare":
        assert r["version"] == 3 and r["doi"].endswith(".v3") and r["files"][0]["size"] == 13
        assert out["compare"]["second"]["access"]["fileStatus"] == "embargoed"
    elif name == "dryad":
        assert r["version"] == 2 and r["status"] == "Published" and "fixture" in r["keywords"]
    elif name in ("pangaea", "mendeley-data"):
        assert r["doi"].lower() == first.lower() and r["source"] == "DataCite public DOI metadata only"
        assert r["publisher"] == "Fixture publisher" and r["summary"] == "Fixture abstract"
        assert out["citation"]["access"]["filesPartial"] is None
    elif zen:
        assert r["doi"] == "10.5281/zenodo.10916799" and r["conceptDoi"] == "10.5281/zenodo.4000"
    assert out["inspect"]["lookup"]["cacheHit"] is False
    for fmt in ("apa", "bibtex", "ris"):
        exported = out[fmt]
        assert exported["lookup"]["cacheHit"] is True and exported["format"] == fmt
        assert "Test citation" in exported["citation"] and "Proposed title" not in exported["citation"]
    assert out["bibtex"]["citation"].startswith("@") and r["doi"] in out["bibtex"]["citation"]
    assert out["ris"]["citation"].startswith("TY  -") and "DO  - " + r["doi"] in out["ris"]["citation"]
    assert out["compare"]["lookup"]["first"]["cacheHit"] is True
    assert out["compare"]["lookup"]["second"]["cacheHit"] is False
    e = out["edit"]
    assert e["mode"] == "local_preview_only" and e["lookup"]["cacheHit"] is True
    assert e["source"]["citation"]["title"] == "Test citation"
    assert e["draft"]["title"] == "Proposed title" and e["draft"]["creators"] == ["Draft Author"]
    assert e["draft"]["doi"] == e["source"]["citation"]["doi"] and e["draft"]["url"] == e["source"]["citation"]["url"]
    assert {x["field"] for x in e["changedFields"]} == {"title", "publicationDate", "creators", "notes"}
    assert e["resetChanges"] == {} and "Proposed title" in e["apaStyleDraft"]
    for fmt, prefix in (("bibtex", "@"), ("ris", "TY  -")):
        draft = e["draftExports"][fmt]
        assert draft.startswith(prefix) and "Proposed title" in draft and "Draft Author" in draft
        assert r["doi"] in draft and "Public fixture note" not in draft
        assert "Test citation" in out["reset"]["draftExports"][fmt]
    assert out["reset"]["changedFields"] == [] and out["reset"]["draft"]["title"] == "Test citation"
    assert out["source unchanged"]["record"]["title"] == "Test citation" and out["source unchanged"]["lookup"]["cacheHit"] is True
    assert out["refresh"]["lookup"]["cacheHit"] is False
    assert out["compare"]["first"] and out["compare"]["second"]
    if zen:
        assert "10916799" in out["bibtex"]["citation"]
        assert out["brief"]["citation"]["doi"] == "10.5281/zenodo.10916799"
        assert out["brief"]["conceptDoi"] == "10.5281/zenodo.4000"
        assert "same" in out["compare"]["relationship"].lower()
        assert out["compare"]["files"]["changed"] == ["data.csv"]
        assert "same release" in out["same"]["relationship"]
    else:
        assert out["citation"]["lookup"]["cacheHit"] is True
        assert out["citation"]["citation"]["title"] == "Test citation"
        assert out["citation"]["citation"]["creators"] == ["Sample Author"]
        assert out["citation"]["format"] == "json"
        changes = {r["field"]: r["status"] for r in out["compare"]["comparison"]}
        assert changes["title"] == "different_reported_value"
        assert changes["reportedLicense"] == "unknown"
        assert out["compare"]["relationship"] == "distinct_returned_identifiers_version_family_unconfirmed"
        assert out["same"]["relationship"] == "same_returned_identifier"
        assert any("metadata" in s.lower() for s in out["compare"]["limitations"])
    # Only the two searches, two exact identifiers, refresh and 429 may reach fetch.
    expected_requests = 6
    # After a quiet time two requests may start together. Each later one waits its turn.
    pause = (expected_requests - 2) * INTERVALS.get(name, 1100)
    assert errors.splitlines() == ["fixture_requests=" + str(expected_requests), "fixture_pause_ms=" + str(pause)], (name, errors)
    return name, len(calls), len(inventory), expected_requests


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(check, CASES))
    for name, count, tools, requests in results:
        print(name, count, "workflow checks passed;", tools, "read-only tools;", requests, "fixture requests")
    print("Total:", sum(count for _, count, _, _ in results), "fixture-backed workflow checks across six Finders;", sum(requests for _, _, _, requests in results), "fixture requests.")


if __name__ == "__main__":
    main()
