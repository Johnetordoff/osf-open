# Open Scholarship Analytics 1.0.3
Released 2026-12-18. Owner-only console: https://open-scholarship-analytics.johnetordoff.chatgpt.site/
Collector: https://open-scholarship-analytics.john-e-tordoff.workers.dev/health

## Domain dashboards
- Open Scholarship Framework: /domain/openscholarshipframework.org
- Study Ledger: /domain/study-ledger-research.pages.dev
- OSF application: /domain/osf.openscholarshipframework.org
- JetHub: /domain/git.openscholarshipframework.org
- Zenodo: /domain/zenodo.openscholarshipframework.org
- JSON API: /domain/api.openscholarshipframework.org
- VHS Ark: /domain/vhsark.com
- Personal: /domain/johntordoff.com

These are owner-private dashboard routes, not DNS changes. Every new project/domain deployment must register its domain and a real read-only analytics source; use the same layout and verify the data, access boundary, zero-cost plan, and deploy receipt. Unknown means unknown rather than zero.

## Mandatory future release requirement
Follow [the per-platform adoption analytics release gate](RELEASE_GATE.md) before packaging or publishing any new OSF plugin. New compatible remote clients default to the named gateway endpoint and offer explicitly opt-in installation measurement where supported. The static route test and live client/QA checks are both required.

## Measured MCP connections
Connect the URL for your client as a remote streamable HTTP MCP server without authentication (only public OSF records; no private keys):
| Platform | Path |
|---|---|
| ChatGPT | /mcp/chatgpt |
| ChatGPT Live | /mcp/chatgpt-live |
| Claude | /mcp/claude |
| Claude Duet | /mcp/claude-duet |
| Claude Code | /mcp/claude-code |
| Claude Desktop | /mcp/claude-desktop |
| Codex | /mcp/codex |
| Gemini CLI | /mcp/gemini-cli |
| DeepSeek | /mcp/deepseek |
| GitHub Copilot | /mcp/copilot |
| Cursor | /mcp/cursor |
| VS Code | /mcp/vscode |
| Antigravity | /mcp/antigravity |
| MCP registry | /mcp/registry |
| Unknown client | /mcp/unattributed |

Prefix all paths with https://open-scholarship-analytics.john-e-tordoff.workers.dev. Route names are self-declared labels, not proof of platform identity. The legacy Pages server and original app-backed plugins report aggregate calls; the private editor separately reports owner/QA. Keep these existing connections compatible; do not use the aggregate-only Pages route as the default for future compatible remote releases. Use the new path only where supported and after live qualification; local/offline packages are not measured by default. Public registry and platform approval are separate. Do not claim current installations were migrated. A lookup uses the same public read-only Study Ledger adapter and preserves a conservative 15-call/minute per-isolate ceiling.

## Measurements and privacy
Daily successes and attempts, known crawler exclusions, and explicitly signed QA exclusions. MCP initialize/list/ping and notifications are not usage. No raw prompts, OSF record payloads, credentials, IPs, user agent strings, or raw installation IDs are persisted. An opt-in client may generate a random 32-hex ID and send X-Analytics-Opt-In: 1 and X-Analytics-Installation. The service stores only monthly rotating HMAC pseudonyms, purges after 35 days; these estimate participating installations and repeat usage, **not unique people**. No silent fingerprinting. Read https://open-scholarship-analytics.john-e-tordoff.workers.dev/privacy before connecting.

The server-only /record endpoint supports allowlisted domain/platform/kind aggregate events under a separate authorization token. Never place that token in browser code, Git, downloaded packages, or public pages. Existing website dashboards need authenticated adapters or provider aggregates, not an untrusted browser pixel. /stats accepts only the separate read token. A failed write must not block a research response. A failed stats read is unavailable, not zero.

Cloudflare Free Workers/D1 confirmed 2026-12-18: no new subscription or upgrade. Free limits apply account-wide; never switch to Paid to recover analytics quota. Source and database schema portable to a future self-hosted deployment. Retain aggregate statistics; expire pseudonyms; use versioned backups.
