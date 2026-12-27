# ChatGPT adapter

This directory implements a stateless MCP endpoint for a private ChatGPT Site. It runs as an ES module with the Web Fetch API. The [Python server](../server.py) and the [Worker](worker.mjs) both load [the same tool definitions](../tools.json). Keep both implementations and tests in sync when changing a tool.

## Check and build

Use Python 3.12+ and Node.js 24 from the study-ledger directory. The Python builder uses Node to verify the emitted Worker offline. No npm installation is needed.

```sh
node --test chatgpt/worker.test.mjs
python3 ../scripts/build_worker.py --study-ledger
```

The first command uses offline fixtures. The second bundles the definitions and code into `dist/server/index.js`, imports the bundle, and verifies the advertised tools. Supply an output directory to the Python build command to put `index.js` directly in a Site's `worker/` folder.

## Connect a private deployment

1. Create a private ChatGPT Site that uses a Worker ES module, or open the existing Site for an update. Keep the Site ID and any hosting credentials outside this public repository.
2. Build the Worker into the Site's `worker/` folder. Preserve its hosting manifest and add `"mcp"` to the `capabilities` array in `.openai/hosting.json`. The Site build must emit `dist/server/index.js`.
3. Publish to the intended private audience. Sites handles ChatGPT identity and access before forwarding requests. The Worker never forwards caller credentials to OSF. If you run the Worker elsewhere, provide access control and rate limits at the host.
4. Select the plugin created for the Site under **Plugins → Created by you**. Install or connect if prompted. Open a fresh chat with OSF Open and try a public record. Verify the source links against OSF. If present, the optional [review skill](../skills/review-study/SKILL.md) guides study comparisons.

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

## Public Study Ledger server

The independent [public deployment](https://study-ledger-research.pages.dev/) uses Cloudflare Pages advanced mode. Its remote endpoint is `https://study-ledger-research.pages.dev/mcp`. The original private Site remains separate. Use one connection per client to avoid duplicate tools.

Run `python3 ../scripts/build_worker.py --study-ledger` then `node chatgpt/pages.mjs` from the Study Ledger folder. The latter builds a public `dist/pages` bundle with the Worker and a static fallback. It limits reads to 15 per minute per runtime instance, with no shared global quota or per-user tracking. A runtime restart resets its counter. For a dedicated public Worker, configure PUBLIC_HOST as 1 and bind LOOKUPS to a rate limiter. Disable application logging. Only set OPENAI_CHALLENGE when the portal assigns a verification value for this hostname.

Run `python3 clients/archives.py` to rebuild direct install archives. The separate publisher package uses `python3 chatgpt/package.py https://study-ledger-research.pages.dev path-to-icon.png` with a square PNG export of icon.svg. Supply the verified host walkthrough URL with `--demo` before submission. Review cases live in [review.json](review.json). Recheck the four pages and test every workflow on the saved portal version. Confirm the publisher identity and platform eligibility before the responsible developer makes any declarations.

### Hosted adapter 0.3.2

Comparison accepts an exact HTTPS doi.org link in OSF’s 10.17605/OSF.IO namespace when the suffix equals the independently fetched registration ID. It only checks the preprint’s preregistration field and never follows a DOI URL. A DOI on a different field, or an unrelated registration, gives no match.

Both clients may repeat a read once when OSF returns HTTP 429 with a valid Retry-After of at most two seconds. The original timeout still applies. A longer delay is returned to the caller. The public demo can retry one HTTP 429 per run. It replays only the rejected step, waits up to 60 seconds and uses 60 seconds if the gateway supplies no delay. It does not replay upstream tool errors. The Pages runtime still permits 15 lookups per minute and reports the seconds remaining. Requests rejected by the tool schema do not use a lookup. The registry and client ZIPs are versioned separately from the hosted adapter.

## Quick browser check

Open [the quick check](https://study-ledger-research.pages.dev/check) in your own browser. No credentials are required. The first page load makes no OSF requests. Press **Run check** for four MCP steps and one live comparison. The timer shows individual step durations, including any waits. Press **Cancel** to stop the browser request.

The quick path has a 25-second overall limit. It reports backoff over five seconds immediately. For an unattended recovery attempt, select the longer wait before starting. This allows a single retry after up to 60 seconds and a total of 95 seconds. Both modes respect the requested delay. The original live example still renders its own pair for visitors without JavaScript. These checks cover public reads only.

The public Pages and gateway builds share the OSF provider cooldown using their existing analytics D1 binding. Actual upstream 429/503 responses respect Retry-After; a missing or unusable hint uses a one-hour fallback. MCP tool errors remain errors even when the JSON-RPC HTTP transport is 200. During the hold, no further OSF request is made, and the remaining delay is returned to callers. Apply the additive migration in analytics/osf-provider-hold.sql before deploying both hosts.

The public transport is stateless POST JSON-RPC. An HTTP GET (including an old
SSE probe) returns 405 and Allow: POST; use initialize or server/discover and
then tools/list. Resource, resource-template and prompt inventories are empty,
and listing them never reads OSF. Refresh the exact five advertised tool names;
generic names are not aliases. Unsupported arbitrary operations are refused.
