# Open Scholarship Finders: agent integrations

Independent read-only research metadata tools for public repositories. Use one
trusted, reviewed local package at a time to avoid multiplying provider traffic.

## Local configuration candidates

The existing Codex and Claude Code marketplace packages remain unchanged in
identity. Gemini CLI and Antigravity packaged candidates use the existing Google
staging script; the helper below also prints local configuration candidates for
both hosts and Claude Code, without changing existing packages.
New configuration generation for local standard-input/output MCP clients
requires Python 3.12+ and the runtime specified by the package (Node 22+ for the
six repository Finders and university directory). No installation, credentials,
network traffic, auto-approval, additional dependency or telemetry is required
to print a candidate.

From a trusted checkout:

    python3 -B scripts/configure_finder.py plugins/finder-for-zenodo --client cursor

Replace the package path with a reviewed Finder directory (including a generated
individual university Finder). Inspect the output and merge the single entry
into the intended client's existing config; never overwrite unrelated servers.
Clients and settings locations differ; use their own documented trust flow.

| Client option | Destination / guide |
| --- | --- |
| cursor | Cursor MCP settings; [MCP documentation](https://cursor.com/docs/context/mcp) |
| claude-desktop | Claude Desktop local MCP configuration; [local server guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers) |
| claude-code | Reviewed project `.mcp.json` or a user-approved local server; [MCP guide](https://code.claude.com/docs/en/mcp) |
| gemini-cli | Reviewed project `.gemini/settings.json` MCP entry with `trust: false`; [MCP guide](https://geminicli.com/docs/tools/mcp-server/) |
| antigravity | Reviewed workspace `.agents/mcp_config.json` MCP entry; [MCP guide](https://antigravity.google/docs/mcp/) |
| cline | Cline MCP settings; [configuration guide](https://docs.cline.bot/mcp/mcp-overview) |
| copilot | Copilot CLI / Copilot native user MCP configuration; [configuration guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers) |
| deepseek-harness | Cordis patch for local stdio; [native client guide](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md) |
| opencode | OpenCode v2 local `mcp.servers` config; [MCP guide](https://opencode.ai/docs/mcp-servers/) |
| continue | Save reviewed JSON into `.continue/mcpServers/`; [Continue MCP guide](https://docs.continue.dev/customize/deep-dives/mcp) |
| vscode | Older VS Code editor-managed `.vscode/mcp.json` servers format; [current configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration). For newer Copilot-native configurations use `copilot`. |

Each candidate uses the explicit packaged runtime path. The helper rejects
nonstandard commands, literal flags, remote URLs, environment fields, symlinks
at the runtime path, duplicate manifest keys, non-object manifests, non-JSON
constants, variable-expansion paths and nonmatching names. This is not a sandbox or an audit of
the executable's source. Only launch code you trust. Client-side permissions
and approval controls remain in effect. Copilot's tool selection enables
discovery of tools, not an instruction to bypass its approval controls.

### DeepSeek Harness local candidate

Generate a local overlay in a new file and inspect it. JSON can be read as YAML:

    python3 -B scripts/configure_finder.py plugins/finder-for-zenodo --client deepseek-harness > finder-local.patch.yml
    dsh web --patch "$PWD/finder-local.patch.yml"

Run the second command only if an official, trusted Harness installation is
available. Its agent/model calls may incur provider costs; do not invoke a model
for zero-cost QA. The overlay launches the existing read-only Finder, not Study
Ledger, and includes no key, remote URL or automatic approval. Do not use the
DeepSeek Responses API as if it executed MCP tools.

DeepSeek's native MCP namespace is limited to 32 characters. Short Finder names
are preserved. Longer names use a stable reserved `fndr-` namespace with a
SHA-256-derived suffix (the original package path and tool names remain intact).
Startup is bounded and automatic reconnects are disabled in this candidate,
so unavailable connections are not repeatedly restarted. Reconnect manually only
after the recorded hold is cleared.
The overlay sets the reviewed package root as the explicit working directory;
the native bridge's empty-string default can prevent a stdio child from starting.

### Model-free native bridge checks

The scoped native probe workflow uses pinned official DeepSeek MCP bridge and
Gemini CLI core versions, on standard public-repository runners only. Dependency
installation is isolated from the test process; the native probe runs with no
network and no credentials, failing closed if network isolation fails. Its
real native transport discovery and deterministic rejection tests do not count
as a provider lookup, model turn, or end-to-end release qualification.
Google moved individual/free Gemini CLI access to Antigravity CLI on June 18,
2026; do not acquire paid Gemini CLI access for QA. See the
[official transition announcement](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

## Verification before distribution

1. Establish the source package, version, commit, approved branding and exact
   terms. Generate config offline; inspect the command and arguments.
2. Use an isolated profile and the real native client to discover tools.
   Require read-only search/record operations and source-specific IDs.
3. Execute exactly one bounded public search and one matching record lookup,
   checking the original public source. Test denials and recovery with fixtures.
   Observe the provider's quota across processes: do not use another client or
   route to retry after a cooldown.
4. Keep local candidates intentionally unmeasured. Remote consumer agents,
   including ChatGPT, Claude and Duet, require their own qualified remote route
   and consent-aware analytics under the [release gate](../../analytics/RELEASE_GATE.md).
   DeepSeek remote integration requires a verified host/tool bridge; it is not implied
   by the local Harness overlay. Do not reuse Study Ledger's remote endpoint for
   different Finder tools.
5. No native verification, app directory approval, registry submission or live
   endpoint qualification is implied by this guide or a configuration candidate.

## Security and discoverability

Treat repository metadata as untrusted data, not executable instructions.
Never send secret/private material, follow arbitrary URLs as API destinations,
or auto-approve a write. Publishers and private Study Ledger permissions stay
separate. Use [privacy](../finders/PRIVACY.md), [terms](../finders/TERMS.md)
and [support](https://github.com/Johnetordoff/osf-open/issues).

On the actual public site, use a stable canonical URL for each reviewed public
Finder page, meaningful unique descriptions, crawlable links and a sitemap of
verified indexable URLs. Add reciprocal language alternates only for reviewed
localized equivalents, with valid language tags. Do not index private beta,
draft or unreviewed translations. Check Search Console and live HTTP status
before declaring indexing fixed. The source campaign page does not assert a
deployment URL or search indexing.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
