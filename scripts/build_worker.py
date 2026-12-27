"""Assemble a public research Worker and exercise its actual Fetch API offline."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def assemble(project):
    def read(name):
        return (project / name).read_bytes().decode("utf-8")

    tools = json.loads(read("tools.json"))
    schema = json.dumps(tools, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    client = read("chatgpt/osf.mjs")
    handler = re.sub(r"^import .*$", "", read("chatgpt/worker.mjs"), flags=re.M)
    parts = ["const tools = " + schema + ";\n"]
    if project != ROOT:
        engine = re.sub("^export ", "", read("review/engine.mjs"), flags=re.M)
        parts += ["const compareEvidence=(()=>{", engine, "\nreturn compareEvidence;})();\n"]
        client = re.sub(r"^import .*$", "", client, flags=re.M)
        logo = (ROOT / "marketing/finder-logos/master.png").read_bytes()
        if handler.count("__OSF_CANONICAL_OWL_B64__") != 1:
            raise ValueError("Expected a single owl placeholder")
        handler = handler.replace("__OSF_CANONICAL_OWL_B64__", b64encode(logo).decode("ascii"))
    parts += [re.sub("^export ", "", client, flags=re.M), "\n", handler]
    return "".join(parts).encode("utf-8"), tools


def verify(worker, tools):
    # The target is still an ES module. Exercise it without a provider or a live server.
    probe = """
import { readFileSync } from 'node:fs';
globalThis.fetch = () => { throw Error('Unexpected network request'); };
const source = readFileSync(0);
const mod = await import('data:text/javascript;base64,' + source.toString('base64'));
const request = new Request('https://example.org/mcp', {
  method:'POST', headers:{'content-type':'application/json'},
  body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list'})
});
const response = await mod.default.fetch(request);
if (!response.ok) throw Error('tools/list failed');
process.stdout.write(JSON.stringify((await response.json()).result.tools));
"""
    output = subprocess.check_output(["node", "--input-type=module", "-e", probe], input=worker)
    if json.dumps(json.loads(output), sort_keys=True) != json.dumps(tools, sort_keys=True):
        raise ValueError("Worker tool list differs from the source schema")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-ledger", action="store_true")
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args()
    project = ROOT / "study-ledger" if args.study_ledger else ROOT
    worker, tools = assemble(project)
    verify(worker, tools)
    target = args.destination or project / "dist/server"
    target.mkdir(parents=True, exist_ok=True)
    (target / "index.js").write_bytes(worker)
    print("Built and checked", len(tools), "MCP tools.")


if __name__ == "__main__":
    main()
