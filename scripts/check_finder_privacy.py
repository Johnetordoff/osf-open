"""Exercise each installed Finder over stdio with synthetic, private-looking inputs."""
import json
import subprocess
import sys
from urllib.parse import quote

from check_finder_workflows import CASES
from repository_finders import DIRECTORY, EVIDENCE_FINDERS, FINDERS, ROOT

QUERIES = (
    "  Bearer private-fixture", "client_secret=private-fixture", "view_only: private-fixture",
    "api-key:private-fixture", "Authorization: Basic private-fixture", "password = private-fixture",
    "private-fixture@example.invalid", "https://example.invalid/private-fixture",
    "X-Amz-Signature=private-fixture",
)
DRAFT_CASES = (
    {"notes": "client_secret=private-fixture"},
    {"publisher": "view-only: private-fixture"},
    {"title": "https://example.invalid/a?X-Amz-Signature=private-fixture"},
    {"creators": ["Public Name", "private-fixture@example.invalid"]},
    {"version": "https://user:private-fixture@localhost/a"},
)

# A generic transport error also produces isError. Fail the child independently
# if a request was attempted, even when the plugin catches the exception.
OFFLINE = """
globalThis.fetch = async () => {
  process.exitCode = 1;
  throw Error('Unexpected fetch');
};
"""


def check(provider):
    folder = ROOT / "plugins" / ("finder-for-" + provider)
    frames = []

    def call(tool, args):
        frames.append(json.dumps({"jsonrpc": "2.0", "id": len(frames) + 1, "method": "tools/call",
                                  "params": {"name": tool, "arguments": args}}))

    if provider == DIRECTORY:
        for query in QUERIES:
            call("find_repositories", {"query": query})
            call("university_search", {"query": query, "source": "S4306402624"})
    else:
        tool = "search_zenodo" if provider == "zenodo" else provider.replace("-", "_") + "_search"
        for query in QUERIES:
            call(tool, {"query": query})
    query_count = len(frames)
    if provider in EVIDENCE_FINDERS:
        edit = "edit_draft_zenodo" if provider == "zenodo" else provider.replace("-", "_") + "_edit_draft"
        key = "record" if provider == "zenodo" else "id"
        for changes in DRAFT_CASES:
            call(edit, {key: CASES[provider][1], "changes": changes})
    preload = "data:text/javascript," + quote(OFFLINE)
    command = ([sys.executable, "-I", "-B", str(ROOT / "scripts/finder_fixture.py"), "--offline", "runtime.py"]
               if (folder / "runtime.py").is_file() else ["node", "--import", preload, "scripts/server.mjs"])
    run = subprocess.run(command, cwd=folder,
                         input="\n".join(frames) + "\n", text=True, capture_output=True, timeout=15)
    assert run.returncode == 0, (provider, "private input reached transport or runtime failed")
    assert "private-fixture" not in run.stdout + run.stderr, (provider, "input echoed")
    replies = [json.loads(line) for line in run.stdout.splitlines()]
    assert len(replies) == len(frames), provider
    for i, reply in enumerate(replies, 1):
        assert reply["id"] == i and reply.get("result", {}).get("isError") is True, (provider, i)
    return query_count, len(frames) - query_count


if __name__ == "__main__":
    counts = [check(provider) for provider in FINDERS]
    print(sum(q for q, _ in counts), "private queries and", sum(d for _, d in counts),
          "private draft edits rejected locally without echo or fetch")
