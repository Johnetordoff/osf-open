# Local MCP gateway candidate

This is a private, local-only compatibility layer for the tracked Open
Scholarship plugins that already expose portable stdio MCP servers. It opens no
network listener, requires no model account, sends no telemetry and adds no
dependency. The generated registry currently covers **84 plugins**, **84 child
servers** and **193 namespaced tools**.

The registry builder started each child with inherited credential variables
removed and performed only `initialize` and `tools/list`. All 84 passed that
offline discovery check. This does **not** establish native local-model tool
calling or live repository access; both remain explicitly unverified.

## Build and verify

From the repository root:

```sh
python3 -B scripts/build_local_gateway.py --check
python3 -B -m unittest tests.test_local_gateway -v
```

`registry.json` contains the exact allowlisted command, repository-relative
working directory, stable tool mapping and discovered schema for each child.
Regenerate it with `python3 -B scripts/build_local_gateway.py` after a portable
MCP configuration or schema changes.

## Use as an MCP server

Configure a local MCP client to run:

```json
{
  "mcpServers": {
    "open-scholarship-local": {
      "command": "python3",
      "args": ["/absolute/path/to/osf-open/local_gateway/server.py"],
      "cwd": "/absolute/path/to/osf-open"
    }
  }
}
```

The same template is saved as `mcp.example.json`; replace both absolute paths
with this checkout's location before importing it into a trusted local client.

The gateway lists the 193 stable namespaced tools. A tool call starts only its
selected child, forwards one call and closes it. Commands are allowlisted,
repository paths are bounded, child time and output are bounded, inherited
credential variables are removed, and failures return fixed diagnostics rather
than raw child errors. Arguments and results are not logged.

## Optional local-model harness

An already-running OpenAI-compatible local model (including LM Studio's local
server) can exercise a selected plugin without exposing a service publicly:

```sh
python3 -B -m local_gateway.model_harness \
  --endpoint http://127.0.0.1:1234 \
  --model LOCAL_MODEL_NAME \
  --plugin finder-for-zenodo \
  "YOUR REQUEST"
```

For an already-running Ollama instance, use its native local chat API:

```sh
python3 -B -m local_gateway.model_harness \
  --api ollama \
  --endpoint http://127.0.0.1:11434 \
  --model LOCAL_TOOL_CAPABLE_MODEL \
  --plugin finder-for-zenodo \
  "YOUR REQUEST"
```

Only plain HTTP loopback endpoints are accepted. The harness does not install,
upgrade, pull or start a model and requires explicit plugin selection so a
small model is not given every schema at once. No local model executable was
present in the qualification environment, so both API paths have deterministic
protocol tests but no native model pass. A real no-cost local run, followed
separately by an eligible bounded public lookup, is still required before
changing those statuses.

Entries without a portable stdio configuration remain outside this candidate;
they are preserved in the Master Plugin Index for later reconciliation.
