"""Exercise each installed Finder over stdio with synthetic, private-looking inputs."""
import json
import subprocess
from urllib.parse import quote

from check_finder_workflows import CASES
from repository_finders import FINDERS, ROOT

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
    tool = "search_zenodo" if provider == "zenodo" else provider.replace("-", "_") + "_search"
    frames = [
        json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                    "params": {"name": tool, "arguments": {"query": query}}})
        for i, query in enumerate(QUERIES, 1)
    ]
    edit = "edit_draft_zenodo" if provider == "zenodo" else provider.replace("-", "_") + "_edit_draft"
    key = "record" if provider == "zenodo" else "id"
    for changes in DRAFT_CASES:
        args = {key: CASES[provider][1], "changes": changes}
        frames.append(json.dumps({"jsonrpc": "2.0", "id": len(frames) + 1, "method": "tools/call",
                                  "params": {"name": edit, "arguments": args}}))
    preload = "data:text/javascript," + quote(OFFLINE)
    run = subprocess.run(["node", "--import", preload, "scripts/server.mjs"], cwd=folder,
                         input="\n".join(frames) + "\n", text=True, capture_output=True, timeout=15)
    assert run.returncode == 0, (provider, "private input reached transport or runtime failed")
    assert "private-fixture" not in run.stdout + run.stderr, (provider, "input echoed")
    replies = [json.loads(line) for line in run.stdout.splitlines()]
    assert len(replies) == len(frames), provider
    for i, reply in enumerate(replies, 1):
        assert reply["id"] == i and reply["result"]["isError"] is True, (provider, i)


if __name__ == "__main__":
    for provider in FINDERS:
        check(provider)
    print(len(QUERIES) * len(FINDERS), "private queries and", len(DRAFT_CASES) * len(FINDERS),
          "private draft edits rejected locally without echo or fetch")
