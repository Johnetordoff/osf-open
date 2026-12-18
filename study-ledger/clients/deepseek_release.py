"""Build the Study Ledger DeepSeek ZIP or print a local DeepSeek Harness overlay."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = "study-ledger-deepseek"
REMOTE = "https://study-ledger-research.pages.dev/mcp"
FILES = ("LICENSE", "server.py", "osf_api.py", "tools.json", "plugin.json", "server.json",
         "deepseek_bridge.py", "clients/DEEPSEEK.md", "clients/deepseek_release.py",
         "tests/test_compare.py", "tests/test_deepseek.py")


def encode(value):
    # JSON flow syntax is a subset of YAML. Paths remain quoted even with spaces.
    return (json.dumps(value, indent=2) + "\n").encode()


def overlay(local=False, measured=False):
    config = ({"transport": "stdio", "command": sys.executable, "args": [str(ROOT / "server.py")]}
              if local else {"transport": "streamable-http", "url": ("https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/deepseek" if measured else REMOTE)})
    return [{"insert": [{"id": "mcp-study-ledger", "name": "@deepseek-ai/dsh-mcp-client",
                         "config": {"serverName": "study-ledger", **config}}]}]


def archive():
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    plugin = json.loads(files["plugin.json"])
    if plugin["version"] != "0.3.0":
        raise SystemExit("Historical archive generator; rebuild 0.3.2 in a separate directory with releases/0.3.2/rebuild.py. Use --measured-patch for the current route.")
    if json.loads(files["server.json"])["remotes"][0]["url"] != REMOTE:
        raise ValueError("Review the published MCP URL before rebuilding.")
    files["README.md"] = files["clients/DEEPSEEK.md"]
    files["harness/package.json"] = encode({
        "name": "dsh-study-ledger", "version": plugin["version"], "private": True,
        "description": plugin["description"], "license": plugin["license"],
        "dsh": {"bundle": {"patch": "./cordis.patch.yml"}},
    })
    files["harness/cordis.patch.yml"] = encode(overlay())
    files["harness/LICENSE"] = files["LICENSE"]
    output = io.BytesIO()
    with ZipFile(output, "w") as package:
        for name, data in sorted(files.items()):
            info = ZipInfo(f"{NAME}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-patch", action="store_true", help="Print the stdio overlay to stdout")
    parser.add_argument("--measured-patch", action="store_true", help="Print the explicit DeepSeek remote route; does not install anything")
    args = parser.parse_args()
    if args.local_patch and args.measured_patch:
        parser.error("Choose a local or measured remote patch, not both")
    if args.local_patch or args.measured_patch:
        sys.stdout.buffer.write(encode(overlay(local=args.local_patch, measured=args.measured_patch)))
        return
    data = archive()
    output = ROOT / "downloads"
    output.mkdir(exist_ok=True)
    path = output / (NAME + ".zip")
    path.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest() + "  " + path.name + "\n"
    path.with_suffix(".sha256").write_bytes(digest.encode())
    print(digest, end="")


if __name__ == "__main__":
    main()
