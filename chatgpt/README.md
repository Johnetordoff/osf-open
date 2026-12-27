# ChatGPT adapter

This directory implements a stateless MCP endpoint for a private ChatGPT Site. It runs as an ES module with the Web Fetch API. The [Python server](../server.py) and the [Worker](worker.mjs) both load [the same tool definitions](../tools.json). Keep both implementations and tests in sync when changing a tool.

## Check and build

Use Python 3.12+ and Node.js 24 from the repository root. The Python builder uses Node to verify the emitted Worker offline. No npm installation is needed.

```sh
node --test chatgpt/worker.test.mjs
python3 scripts/build_worker.py
```

The first command uses offline fixtures. The second bundles the definitions and code into `dist/server/index.js`, imports the bundle, and verifies the advertised tools. Supply an output directory to the Python build command to put `index.js` directly in a Site's `worker/` folder.

## Connect a private deployment

1. Create a private ChatGPT Site that uses a Worker ES module, or open the existing Site for an update. Keep the Site ID and any hosting credentials outside this public repository.
2. Build the Worker into the Site's `worker/` folder. Preserve its hosting manifest and add `"mcp"` to the `capabilities` array in `.openai/hosting.json`. The Site build must emit `dist/server/index.js`.
3. Publish to the intended private audience. Sites handles ChatGPT identity and access before forwarding requests. The Worker never forwards caller credentials to OSF. If you run the Worker elsewhere, provide access control and rate limits at the host.
4. Select the plugin created for the Site under **Plugins → Created by you**. Install or connect if prompted. Open a fresh chat with OSF Open and try a public record. Verify the source links against OSF. Add [Review Study](../skills/review-study/SKILL.md) for structured study comparisons. An MCP deployment by itself provides only the four tools.
5. In chat or [ChatGPT Live](https://help.openai.com/en/articles/20001274-chatgpt-voice), ask “Use OSF Open to find the preprint zq7gv_v1 and cite its description.” Review any on-screen prompts before proceeding.

## Protocol

The endpoint is `POST /mcp` with `Content-Type: application/json`. It supports `server/discover`, `initialize`, `ping`, `tools/list`, and `tools/call`. Notifications return HTTP 202. Calls return structured data and an equivalent JSON text block. The root page describes the available tools.

A client with access can send a request like this one.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "osf_contributors",
    "arguments": { "kind": "project", "identifier": "ywsdm" }
  }
}
```

Limit incoming request bodies to 64 KiB. Outgoing OSF requests have a ten-second timeout each and a four-MiB response limit. No API token, persistent storage, or OSF write permissions are used.
