# Measured remote client connections (December 18, 2026)

Existing ChatGPT OSF Open and owner-only OSF Open Editor use their original app-backed Sites. Their existing plugin identifiers and audience settings have not changed. OSF Open reports to chatgpt-live; Editor reports separately as chatgpt-editor (owner/QA only).

All previously published Study Ledger remote configurations continue to work at https://study-ledger-research.pages.dev/mcp. Their calls are recorded as unattributed because the shared URL does not prove the calling platform. Existing downloads and registry listings are not users.

For a new connection or an existing remote client that the user chooses to update, select its explicit platform endpoint. Do not alter devices or older installed packages remotely. A client must support MCP Streamable HTTP; retain the local stdio installation if remote is unsupported or not desired.

| Platform | Measured endpoint |
|---|---|
| chatgpt | https://study-ledger-research.pages.dev/mcp/chatgpt |
| chatgpt-live | https://study-ledger-research.pages.dev/mcp/chatgpt-live |
| claude | https://study-ledger-research.pages.dev/mcp/claude |
| claude-duet | https://study-ledger-research.pages.dev/mcp/claude-duet |
| claude-code | https://study-ledger-research.pages.dev/mcp/claude-code |
| claude-desktop | https://study-ledger-research.pages.dev/mcp/claude-desktop |
| codex | https://study-ledger-research.pages.dev/mcp/codex |
| gemini-cli | https://study-ledger-research.pages.dev/mcp/gemini-cli |
| deepseek | https://study-ledger-research.pages.dev/mcp/deepseek |
| copilot | https://study-ledger-research.pages.dev/mcp/copilot |
| cursor | https://study-ledger-research.pages.dev/mcp/cursor |
| vscode | https://study-ledger-research.pages.dev/mcp/vscode |
| antigravity | https://study-ledger-research.pages.dev/mcp/antigravity |
| registry | https://study-ledger-research.pages.dev/mcp/registry |

The primary analytics gateway also supports the same route names, e.g. https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-code. To voluntarily measure an installation (not a natural person), an installation can use the gateway and explicitly set X-Analytics-Opt-In: 1 and X-Analytics-Installation: a persistent randomly generated 32-hex-character identifier. Do not use personal data, accounts, device identifiers, or IP addresses. No installation is counted without opt-in. Local stdio that connects directly to OSF is deliberately not tracked. Shared endpoint metrics are anonymous daily aggregates; no client identity, payload or IP is sent or stored. QA and known bots are excluded. Route labels are self-selected, not a verified provider identity.

Deploy Pages via the existing project with ANALYTICS_DB bound to the existing analytics D1 instance; ANALYTICS_QA_TOKEN stays server-side. No new service or paid subscription. Preview and production should be verified via signed read-only QA calls, with database receipts and call counts unchanged by QA. Reuse the existing production deployment for rollback. Hosted tools stay fail-open if telemetry is unavailable. Historical use cannot be reconstructed from newly collected data.
