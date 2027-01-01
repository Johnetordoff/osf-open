# Open Scholarship Analytics 1.3.2

Health checks make no automatic second GET on an upstream throttle. A registry
run stops on a transport 429 or a tool throttle inside HTTP 200. Keep its fixed
private throttle receipt and the last complete public snapshot. A partial run
cannot write a five-operation tick. Wait for the next eligible window or longer
backoff and verify the missing paths independently before acknowledging them.
Updated 2026-12-20. Owner-only console: https://open-scholarship-analytics.johnetordoff.chatgpt.site/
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

## Distinct account measurement (collector 1.1.0)

Live native OSF Open and public Editor Beta use authenticated Site-scoped account IDs transformed server-side with a keyed HMAC. No raw ID, email, prompt, research record or IP is sent to the collector. Native signed-in successful tool calls count distinct site accounts unless opted out; the owner's verified Site profile is automatically classified as QA. Native preferences are available at each public Site's /analytics-preferences route. Account rows retain up to 35 days; opt-out pseudonyms are retained only to enforce the preference.

Every named gateway route also supports optional linked-account counting. A visitor signs in and explicitly consents at https://osf-open-research.johnetordoff.chatgpt.site/account-link, selects the platform and copies the returned X-OSF-Account-Measurement header into a compatible remote MCP client's secure configuration. The route-bound, 90-day key grants no access to research or OSF accounts. Successful repeats with the same linked account on the same route count once in the reporting window; separate hosts/devices with the same key deduplicate. Disable and delete from the linking portal, or remove the header. Do not embed or distribute individual keys. Owner-issued keys are automatically QA. Unknown/unlinked/offline users remain unknown; platform labels are not verified accounts at those AI providers, and site-scoped accounts cannot be combined into unique human beings. Existing anonymous clients continue working unchanged.

Collector secret: ACCOUNT_KEY (separate high-entropy secret shared with trusted Site issuance and never stored in source). Native Site secrets: ACCOUNT_KEY, ANALYTICS_OWNER_EMAIL (verified owner comparison only), existing ANALYTICS_INGEST_TOKEN. Run schema.sql migrations before releasing compatible collector code. No additional paid services.

## Research workflow quality and feedback
The owner-private dashboard now shows fixed operation types, technical success/error and duration buckets (no raw request payloads). Public Study Ledger Pages, named gateway routes, OSF Open and public Editor Beta report dispatched tool operations. Early gateway capacity/upstream failures are separate quality outcomes. Legacy history cannot be retroactively classified; actual research purpose is known only when volunteered. The voluntary signed-in [feedback form](https://osf-open-research.johnetordoff.chatgpt.site/feedback) offers task purpose, helpfulness and issue categories; a keyed day/platform pseudonym replaces duplicate daily responses. Normal, QA and crawler diagnostics stay separate. Feedback rows retained 35 days. Report only observed results. See release gate for live persona and correctness checks.


## Registry protocol diagnostics (1.2.1)
The private authenticated stats response adds `errors`: daily aggregate categories, allowlisted JSON-RPC code (0 = unknown), HTTP status (0 = no response), route, operation and QA/crawler/normal class. No argument values, request IDs, arbitrary error strings or payloads are stored. Historical failures cannot be reconstructed. Strict search validation remains intact; known invalid-parameter responses include a fixed corrective hint. Do not rely on HTTP 200 alone: check the JSON-RPC version, matching ID, error and result. The live regression probe uses the actual Registry route and synthetic health-check identification to avoid counting adoption.


## Native fetch and Codex protocol diagnostics (1.2.2)
The unknown-tool result instructs callers to discover the actual tools/list schema, without echoing the arbitrary name; tool error reasons distinguish malformed public identifiers, unavailable records (not distinguishing private from missing records), response mismatch, rate limits, network and malformed upstream responses. Authenticated native OSF Open ingestion accepts only fixed diagnostic categories, never arbitrary strings, request IDs, record IDs, raw messages or payloads. Test invalid inputs, confirm safe telemetry and recover with a known public read. Historical request details remain unknown. The native Site and exact bundled deployment must both pass their own regression gates.

## Request and page-delivery coverage (1.2.3)
Count successful HTML page responses in the native OSF Open Site without cookies, paths, query strings, referrers or account identity; successful page deliveries are not unique people. Authenticated server-side ingestion counts even a single response, and identifies owner/QA and observable crawlers. Rejected HTTP requests at named gateway routes and native MCP, plus failed handshake/method requests, produce separate `protocol_request` events and diagnostic rows; successful discovery and notifications are not adoption. Reserved standardized JSON-RPC server codes are retained; arbitrary numeric values are grouped as unrecognized, without storing the number. A rejected transport request is not counted as a tool attempt. No new subscriptions; delivery is best effort and may fail during collector outages or quota exhaustion. Other domains, legacy direct endpoints and offline usage need their own qualified adapters. Review new normal diagnostics, reproduce with an excluded fixture, keep validation strict, and verify recovery and analytics separately.

## Tool response measurement

A gateway call earns success when the matching JSON-RPC reply contains Study Ledger's text content array and no error. A missing content array, malformed text block or invalid result type gets no adoption credit. Empty arrays remain valid. A successful HTTP status alone cannot establish success.

The gateway forwards server-sent events immediately. A separate observer reads through progress notifications and unrelated IDs until the first complete matching reply. The observer stops after 1 MiB or five seconds on either transport. It records an unverified attempt with a fixed diagnostic at either limit, leaves delivery intact, and never saves event data. Successful discovery is excluded from adoption. Only JSON error replies can receive corrective hints.


## Plugin feedback form

`POST /plugin-feedback` stores answers from the signed-in product form. Only the trusted Site can submit, and each answer needs a Cloudflare Turnstile proof. The table holds fixed choices and a daily code for each plugin. Rows expire within 35 days. Survey answers never count as usage.

Apply `plugin-feedback.sql` before deploying a collector with this route. Set the `FEEDBACK_TURNSTILE` secret, or the route answers 503. The products it accepts are listed in `feedback-plugins.mjs`. Put any product that is not in this public repository in the `FEEDBACK_PLUGINS` Worker variable, separated by commas. Without that variable the form rejects those products.

This route ran in production as version 1.2.11 before it was added here. Before every deploy, compare the live Worker with the last released bundle so a deploy cannot remove a route that exists only in production.

## Hourly public tool checks (1.2.5)

Apply `analytics/checks.sql` and the additive `analytics/checks-history.sql` once per D1 database. Deploy the Worker before replacing the daily trigger with a `17 * * * *` trigger. All five tools run at minute 17 of each UTC hour. Only the 03:17 UTC tick runs the existing 35-day cleanup. The Worker accepts the original `17 3 * * *` trigger during rollout. Restore that daily trigger before rolling back to a version without hourly routing.

Each hourly check writes a private `registry_check_history` entry containing its scheduled UTC time and five pass/fail flags. The table holds up to 168 slots, one per hour of the week. A later week reuses the slot. Duplicate deliveries for the same tick preserve its first result, and manual checks update only the latest public snapshot. Review failures in timestamp order and check for gaps. A missing hour is unverified. No raw content or user information enters the history table.

The scheduled job invokes the bundled registry handler in process. It checks matching JSON-RPC IDs, the actual text and structured results, an exact project, usable search arguments, nonempty file and contributor lists, and an explicit registration link with an 18-day interval. Each call counts against the normal lookup budget and is marked as a health check. These are excluded from adoption. Malformed calls still have diagnostic receipts but do not exhaust the budget for valid lookups.

`GET /checks.json` serves only the latest check time in UTC and five booleans. It never launches research queries. When the snapshot is missing or malformed, it returns HTTP 503 and six null fields. The public pages expire results after 90 minutes. A changed public record can fail a check. Review the original record before changing any fixture. The hourly job checks application behavior inside the Worker. Run the external probe below after a release to cover HTTP and client discovery as well.

Run `bash scripts/check_offline.sh` with Node 24 and Python 3.12+. After deployment, run `python3 analytics/verify-registry.py`, then `python3 analytics/verify-recovery.py`. Verify the excluded traffic class and unchanged adoption counts. Keep the previous Worker deployment available for rollback. For a snapshot failure check the migration and trigger, then rerun the same public checks. Never set a successful result by hand or erase failed calls.

## Framework checks (1.2.6)

Apply `review.sql` and `framework.sql` in order. Keep the 17-minute registry trigger, then deploy and add `4,9,14,20 * * * *` as a second trigger. Roll back by removing only the second trigger and restoring the previous version. Never drop history on rollback.

Each hour the worker checks Projects database readiness and its signed-out OAuth form, the OSF Open example and the Framework homepage. Every other gateway route gets discovery and a public record check using the same in-process dispatcher and rate limit as user requests. The legacy Pages endpoint receives those checks over HTTPS. After a release use `node analytics/verify-framework.mjs` to test the deployed routes over HTTPS outside the scheduled windows. Allow two lookup windows. This proves route behavior. Each host's native workflow, signed-in access and private file restoration require independent evidence.

The private `framework_check_history` table retains seven days per integration. Check scheduled times, the expected set from `frameworkGroup` and the five registry results independently. The public tool panel reports the registry checks only. Neither a missing receipt nor a rejected permission request confers a passing result.


## Failure attribution (1.2.8)

Run `analytics/failure-evidence.sql` on the existing D1 database before upgrading the Worker.
The migration only adds an empty aggregate table. Keep it in place if rolling the code back.
The earlier daily counts cannot be attributed retroactively.

The private `/stats` response includes `failure_evidence` for up to 35 UTC days. These
rows describe failures already in the request totals. Never add them to those totals.
Inspect the hourly category, integration, standard HTTP and RPC method, operation,
status and reason. A status of 0 means the status was unavailable. A reason of
`unspecified` covers missing or rejected diagnostics from older senders.

- `verified_qa` covers trusted owner or test flags, signed test credentials and the Worker's own scheduled gateway calls. External probes without credentials remain automation hints.
- `automation_hint` is an unverified crawler or health-check marker.
- `native_account` and `linked_account` indicate account evidence from trusted Site
  ingestion or an unexpired, route-specific measurement token. A program can also use an account.
- `unknown` includes anonymous, opted-out and unverifiable callers. Do not infer people from this count.

The SQL checks the existing opt-out preference without storing a digest in failure rows.
Failures never add active accounts or installations. A signed test with a crawler marker
counts only as QA. Retention runs with the existing daily cleanup. Use Node 24 and run
`node --test analytics/bundle.test.mjs analytics/collector.test.mjs` after rebuilding the bundle.

### Shared provider cooldown
Apply the additive `analytics/osf-provider-hold.sql` migration to the existing shared D1 database before deploying the Worker and Pages bundles. A real upstream 429 or 503 preserves a valid Retry-After (delay or HTTP-date); missing/invalid values use a conservative one-hour public-host hold. The deadline is shared across routes and builds; a longer deadline cannot be shortened by an earlier in-flight call. During a hold, tool calls return an explicit unsuccessful cooldown result without contacting OSF. A real 503 is counted as upstream_503, not success; held calls are provider_cooldown. Local memory is the fallback for an unavailable database; it cannot coordinate across isolated processes. Do not reset the hold to force a QA pass. Discovery remains available, and scheduled Registry checks stop after a provider hold.

### Protocol negotiation and unknown tool diagnostic categories
On the stateless JSON transport an HTTP GET requesting an SSE stream correctly
returns 405 with Allow: POST and a fixed recovery explanation. The bounded
sse_not_supported reason separates this expected negotiation from other
unsupported HTTP methods; prior 405 records remain unchanged. Clients may
enumerate the advertised empty resource, resource-template, and prompt
inventories on legacy or modern MCP without fetching a provider or counting
adoption. No resources/prompts are published; get/read refusals remain explicit.
Unknown tools return -32602 with the current five advertised names and a refresh
instruction, not guessed aliases. The aggregate error keeps unknown_tool; for
new failure_hourly records only, operation may classify exact generic names
(search, fetch, lookup, record, list_tools) or missing names with bounded labels.
Arbitrary caller-chosen names, values and identifiers are not saved. Other
unknown methods are still refused; fixed standard method categories allow
triage without retaining arbitrary method strings. Do not count negotiation
refusals as runtime defects or erase old evidence.

### Interpreting a failed public lookup

HEAD and OPTIONS on a known MCP route return 204 with the supported message type. Neither request calls the provider or counts as adoption. Cross-origin requests are refused. GET and event-stream negotiation still return 405 with POST guidance. Use POST with JSON-RPC 2.0 and omit the ID on notifications.

During a shared provider interruption, the current scheduled group stops further record requests. Unrelated page checks continue. A deferred integration is unverified. A partial registry run leaves an interruption receipt in framework_check_history and cannot replace a complete five-tool snapshot. Honor the shared deadline before another provider check. A malformed reply, inaccessible public record and failed connection remain distinct. Use the matching search result's lookup object and never treat a collection index URL as a record.

Run the bundled tests to cover the metadata, input, interruption and recovery cases. Review actual recovery per client and operation before acknowledging counters. New occurrences on the same day must stay visible.

## Candidate: adoption-first usage evidence

The owner-private report can distinguish measured site/linked accounts, returning
accounts (two or more UTC activity dates in the requested retained window),
explicit opt-in installations, and unverified calls. Account-platform-domain pairs
are reported separately; summing them does not deduplicate people. No account data
is backfilled. Returning a successful call does not establish search intent,
correctness, or a human operator.

The existing account_daily table supplies the returning metric without additional
identity writes. The exact Finder plugin counters remain gateway-only. Apply
success-evidence.sql before enabling the additional optional aggregation, set
USAGE_SUCCESS_EVIDENCE=1 only after privacy disclosure and free-plan quota checks,
and keep the feature off if either gate fails. The candidate adds at most one
best-effort aggregate write per successful dispatched tool response. Opt-out
records suppress account evidence. No new identifiers, raw tool names, parameters,
query text, record IDs, files, or messages are persisted. Unknown direct routes stay
unattributed. Existing anonymous and offline workflows continue working. QA,
crawler hints, native and linked accounts, and unknown evidence are separate.
The extra table is retained 35 UTC days; turning off the flag does not stop cleanup.

The new evidence counts overlap existing successful tool calls, not additional
traffic. Missing/disabled collection is unavailable, not zero. No historical
successes can acquire source evidence after the fact. A successful anonymous
operation could still be a bot; a measured account could still use automation.
Do not infer independent adoption from either alone.

Rollout requirements: rebuild the exact bundle, run the full offline suite,
review live collector and dashboard parity, test in isolated/signed QA, verify
both migration and owner-only read access, review disclosure, logs and aggregate
D1 quota, then enable with a reversible flag. No paid plan or upstream probes for
analytics. If needed, disable the flag while retaining research delivery and
existing counts. Do not drop tables or rewrite historical evidence.

### Next product measurement priorities (not implemented by this candidate)

1. Coverage: qualify exact product attribution on each gateway/native/direct
   deployment; do not assign a shared host to a guessed plugin. Report missing
   adapter support, not zero. Use authorized provider dashboard aggregate metrics
   independently with known window/definitions; no scraping sign-in sessions.
2. Result quality: classify search responses as nonempty/empty/unavailable using
   verified per-tool structured response schemas; report counts and denominator.
   For search-to-retrieval conversion, count eligible consented workflows with a
   successful search and a subsequent successful retrieval; divide by eligible
   workflows with a successful search; do not divide aggregate retrieval calls by
   searches. Label no-return workflows and incomplete observations separately.
3. Workflow sequences: on explicitly opted-in clients that can observe the user's
   own workflow locally, emit a bounded summary of ordered step categories
   (search, retrieve, list files, compare, cite, edit, publish); aggregate only,
   no raw prompts, exact records, persisted session IDs or private payloads. Use a
   locally defined session boundary and deduplicate transport retries before
   emitting. Unsupported and direct clients stay unknown.
4. Parameter insights: finite per-operation categories only, e.g. keyword/title/
   identifier search mode (not the keyword/title/identifier itself), record kind
   from a schema enum, date-filter present/absent, limit bucket, sort-mode enum,
   result-count bucket and technical error category. Never persist literal
   arguments, URLs, filenames, subject keywords, exact dates or identity.
5. Real research usefulness: optionally collect fixed categories on the existing
   feedback form. Show sample size and unknown coverage; never imply satisfaction
   from technical success. No synthetic adoption or feedback.

Future workflow/parameter instrumentation requires its own opt-in/disclosure,
allowlist, retry/deduplication, source-specific schema oracle, disabled/unsupported
coverage, low-cardinality/no-identifier tests, free-quota and independent native
release gates. This candidate does not join historical traffic into workflows.


## Consent-based workflow summaries (1.3.2)

Apply `workflow-metrics.sql` to the existing D1 database before enabling
`USAGE_WORKFLOW=1`. The private stats response provides `workflow_metrics`,
`workflow_enabled`, and `workflow_window_from`; unavailable is null rather
than zero. The owner dashboard shows completed search-to-retrieval conversion
and exact plugin/platform sequence aggregates. The denominator is completed,
non-truncated reports with a search; the numerator is those with a later
successful retrieve. No inferred record linkage, native workflow coverage or
user/session deduplication is claimed. Counts are client-reported.

Compatible HTTP clients can use `workflow-client.mjs`:
- Explicitly ask permission to submit coarse workflow summaries; do not default it on.
- Use a signed, route-matched account measurement link obtained from the existing consent portal.
- Construct a reporter for one user-initiated workflow with the corresponding
  `/workflow-summary/<platform>` or `/finder/<exact-slug>/workflow-summary/<platform>` endpoint.
- After an ID-correlated, successful MCP tool response, call `observe(category, reply, requestId)`
  with one of search, retrieve, files, contributors, compare, edit, publish.
  Do not include arguments, query, result text, IDs or filenames in the report.
- Explicitly finish the workflow once. More than six distinct consecutive steps
  are truncated and excluded from conversion, as are explicitly incomplete workflows.
  Cancel on consent withdrawal; do not retry after an ambiguous send.
- Linked QA claims are classified separately; crawlers are rejected and account
  opt-outs suppress writes. Read-only collector stats and 35-day cleanup apply.
  No session or account identifier is persisted in workflow aggregates.
  Already aggregated reports cannot be individually removed or deduplicated.

This is opt-in and requires compatible client integration. Existing remote MCP
clients and direct native plugin routes do not automatically send summaries.
Do not treat lack of reporting as lack of users. Do not add a provider request
or a paid service to qualify this measurement.
