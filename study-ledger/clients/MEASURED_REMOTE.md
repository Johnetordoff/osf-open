# Measured remote client connections (December 18, 2026)

Existing ChatGPT OSF Open and owner-only OSF Open Editor use their original app-backed Sites. Their existing plugin identifiers and audience settings have not changed. OSF Open reports to chatgpt-live; Editor reports separately as chatgpt-editor (owner/QA only).

All previously published Study Ledger remote configurations continue to work at https://study-ledger-research.pages.dev/mcp. Their calls are recorded as unattributed because the shared URL does not prove the calling platform. Existing downloads and registry listings are not users.

For a new connection or an existing remote client that the user chooses to update, select its explicit platform endpoint on the **installation-capable analytics gateway**. All future compatible remote releases must follow the [release gate](../../analytics/RELEASE_GATE.md). Existing named Pages routes remain supported for aggregate-only measurement. Do not alter devices or older installed packages remotely. A client must support MCP Streamable HTTP; retain the local stdio installation if remote is unsupported or not desired.

| Platform | Measured endpoint |
|---|---|
| chatgpt | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt |
| chatgpt-live | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt-live |
| claude | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude |
| claude-duet | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-duet |
| claude-code | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-code |
| claude-desktop | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-desktop |
| codex | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/codex |
| gemini-cli | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/gemini-cli |
| deepseek | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/deepseek |
| copilot | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/copilot |
| cursor | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/cursor |
| vscode | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/vscode |
| antigravity | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/antigravity |
| registry | https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/registry |

The canonical gateway supports opt-in installations, e.g. https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-code. To voluntarily measure an installation (not a natural person), an installation can use the gateway and explicitly set X-Analytics-Opt-In: 1 and X-Analytics-Installation: a persistent randomly generated 32-hex-character identifier. Do not use personal data, accounts, device identifiers, or IP addresses. No installation is counted without opt-in. Local stdio that connects directly to OSF is deliberately not tracked. Shared endpoint metrics are anonymous daily aggregates; no client identity, payload or IP is sent or stored. QA and known bots are excluded. Route labels are self-selected, not a verified provider identity.

Deploy Pages via the existing project with ANALYTICS_DB bound to the existing analytics D1 instance; ANALYTICS_QA_TOKEN stays server-side. No new service or paid subscription. Preview and production should be verified via signed read-only QA calls, with database receipts and call counts unchanged by QA. Reuse the existing production deployment for rollback. Hosted tools stay fail-open if telemetry is unavailable. Historical use cannot be reconstructed from newly collected data.

## Optional linked account measurement

All named gateway routes now accept a voluntarily linked account key. Visit [account linking](https://osf-open-research.johnetordoff.chatgpt.site/account-link), sign in once, choose the exact client label, consent and copy the resulting remote URL and `X-OSF-Account-Measurement` header into the client's supported secure remote HTTP headers. The token expires after 90 days; relinking the same account and label deduplicates its successful calls. Never share keys or put them in prompts, committed configs or packages. Configure them on each device as necessary. If a host does not support custom HTTP headers or uses offline stdio, normal calls remain usable and distinct accounts are not measured. No provider account identifiers are exposed; this measures optional linked accounts, not unique people. Native OSF Open and Editor Beta automatically measure verified Site-scoped accounts with an opt-out preference. Owner and signed QA are excluded from adoption.

## Hosted Finder routes

Hosted Finder plugins use the same gateway with their own route, `https://open-scholarship-analytics.john-e-tordoff.workers.dev/finder/<plugin>/mcp/<platform>`, for example `/finder/finder-for-arxiv/mcp/claude-code`. The gateway forwards only to the Site listed for that plugin in `analytics/finder-routes.mjs` and records the call under that Site's domain. The same opt-in installation headers apply. Check a shipped config with `python3 analytics/check_release_route.py --platform claude-code --finder <plugin> <path>/.mcp.json`.
