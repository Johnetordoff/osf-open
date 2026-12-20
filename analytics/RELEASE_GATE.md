# Mandatory per-platform adoption analytics release gate

Owner decision 2026-12-18. Applies to **every future OSF AI plugin, connector, client package, marketplace update and related domain release**. Use the existing zero-additional-cost owner-private analytics stack, not a new paid service.

## Required before packaging or publishing

1. Register the specific integration and platform in the owner-private dashboard. Every compatible new remote installation must **default** to its own explicit platform-specific, unique-installation-capable MCP endpoint. For Study Ledger the canonical route is `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/<platform>`. See the [route table](../study-ledger/clients/MEASURED_REMOTE.md). Do not default new releases to the original shared Pages URL, an unattributed route, or an aggregate-only Pages path. Keep old URLs and previously installed packages compatible; pinned historical releases and checksums must remain immutable.
2. For Study Ledger run the standard-library static gate on **each actual shipped runtime configuration**, including JSON/YAML/TOML inside release ZIPs. Example: `python3 analytics/check_release_route.py --platform claude-code path/to/config.json`; ZIP members use `release.zip::path/inside/config.json`. Do not pass documentation as if it were runtime config. The check rejects a wrong/shared/aggregate-only route or missing remote route; it does not prove host compatibility or live analytics. A new integration with different tools or a private editor must use its own qualified equivalent endpoint and extend the validation registry rather than route incompatible tools to Study Ledger or weaken access permissions.
3. Provide clear, voluntary installation measurement in clients that support custom headers: explain why counts are collected, then generate a persistent random 32-hex identifier locally after consent and send `X-Analytics-Opt-In: 1` plus `X-Analytics-Installation`. No baked-in shared ID, silent identifiers, raw account/device IDs, IP tracking, fingerprinting, credentials, prompts or research data. On opt-out stop sending these headers; retain functionality. The existing collector stores only rotating monthly HMAC digests and removes installation records after 35 days. Count distinct participating installations per platform within the actual measurement window; do not claim unique people, installations across all time, or cross-platform deduplication. Authorized provider-reported distinct active-user metrics, where actually available at no extra cost, are separately labeled with source/window.
4. Test the actual released package/host workflow: connect, discover tools, perform a read-only public OSF lookup, confirm the correct platform row and QA receipt; verify production and preview where relevant. Prove opt-in behavior with repeated synthetic installation A, installation B, an anonymous call, and the same A on a different platform in isolated QA/test data or offline deterministic tests. Production signed QA must be excluded from attempts, successes and distinct installation counts. Validate unique counts, opt-out, privacy disclosure, owner-only access, quota behavior, and fail-open analytics. Do not create fake production users to test adoption.
5. Attach the version, commit/release, platform, exact endpoint, final artifact check, native-client workflow evidence (not just an HTTP endpoint test), analytics/data receipt, consent and coverage result, owner-only dashboard URL and free-plan receipt. Release gate is incomplete if the remote route isn't qualified. If a platform cannot set opt-in headers, it can have an individually attributed aggregate route but distinct installations remain **unknown**, not zero; flag coverage and use authorized free provider-native aggregate metrics if available. Keep offline local mode intentionally unmeasured and optional; do not covertly instrument or disable offline functionality. Do not claim per-platform users for the old shared URL or registry installs.
6. Reuse current Cloudflare Free Workers/D1 and existing dashboard. No paid analytics, subscriptions, plan upgrades, paid API use, or budget expansion. On free quota pressure preserve research function, gracefully degrade analytics and report unknown data instead of making up counts. Preserve deployment rollback and existing audiences. Keep per-domain dashboards consistent and separate.

Implementation: current collector v1.0.3; legacy public Pages and original app-backed OSF Open/Editor were instrumented rather than forcibly migrated. Production QA verified all 15 legacy/named routes; the previous released archives remain unchanged. Use the gateway for new Study Ledger remote configs because the legacy Pages implementation records aggregate calls only. Source changes and tests do not constitute a new plugin or platform approval.

## Distinct-account release gate (1.1.0 and newer)
- Preserve separate metrics: successful calls, signed-in Site-scoped accounts, voluntary linked account-platform pairs, explicit opt-in installations and QA. Do not infer human or provider-account identities from requests, IPs, devices, or route names. Unknown/unlinked traffic is not zero users.
- Compatible remote hosts must document the voluntary account-link URL and securely configuring the issued X-OSF-Account-Measurement header. Never embed user keys; verify native support before claiming automatic linked measurement. For native Site MCP integrations, verify trusted authenticated identity, HMAC pseudonymization, documented 35-day account-row retention, owner QA exclusion, and a working opt-out/delete preference. For unsigned/unsupported platforms retain anonymous use.
- Before release exercise at least two successful signed QA calls with the same account key and verify the account delta is one in QA only; exercise a second account, invalid/wrong-route and expired key, and opted-out key. Confirm normal counts and installation totals do not increase from testing, and keep evidence. Do not perform normal-mode synthetic tests against production adoption counters.

## Product quality and real user feedback (1.2.0+)
Every public release must provide a reproducible live end-to-end persona walkthrough (not unit tests alone): discover/read/compare or the exact advertised workflow, plus error/recovery and appropriate permissions. Check sampled results against the original public record and record technical outcomes, latency buckets, failures, and any correctness defects. Do not advertise a workflow as complete when only tool discovery, a transport response, or unit tests passed. Resolve release-blocking defects before publication, verify the deployed version, and preserve test receipts. No additional paid tooling. Owner/QA and health-check traffic must stay separate from external adoption and feedback.

Report per-platform counts, fixed operation category, technical outcome, coarse response duration, and voluntary self-reported task purpose and helpfulness. Unknown data must remain unknown; do not interpret a successful tool return as proof of correctness or satisfaction. Provide the shared voluntary [feedback form](https://osf-open-research.johnetordoff.chatgpt.site/feedback) and GitHub support link. Track reported accuracy, missing results, speeds, usability and access defects; prioritize verified reproducible issues, with sample size and limitations. Do not store prompts, queries, research record IDs, private content, IPs, emails, or free-text surveys. Feedback is optional; authenticated daily keyed pseudonyms prevent duplicates and expire with the 35-day feedback rows. Explicitly identify coverage gaps and explain that operation categories are not actual user intent. No synthetic external reviews or adoption claims.


## Registry protocol regression gate (1.2.1)
Before deployment test the gateway against the actual upstream dispatcher, not only a success mock. Exercise initialize, tools/list, required fields missing, wrong field type, corrected valid search, JSON-RPC error even with HTTP 200, malformed or missing response, mismatched ID, HTTP 429 and upstream failure. Assert fixed diagnostic categories, correct QA exclusion and no argument values, raw messages, request IDs or research contents in telemetry. After deployment run the live registry probe; require the expected error codes, actionable hints and successful corrected lookup, and verify database error counters in the excluded traffic class. Never claim a historical request was replayed unless its safe test fixture actually exists.


## Native OSF Open / Codex recovery regression (1.2.2)
Every change to the native fetch adapter or measured routes must exercise a malformed identifier, inaccessible record, wrong returned record ID, unknown tool, tool discovery, successful corrected public fetch, failure telemetry and QA/adoption separation. Test the actual native Site artifact and exact gateway bundle; a valid negative test remains a rejected request. Native Site must emit only fixed categories to authenticated ingestion. Test after deploy using the actual OSF Open plugin and Codex HTTP route; use owner QA and health-check labels. Do not treat deliberately rejected requests as externally observed defects.

## Failure review and regression coverage

Run the registry probes at minute 17 and the other integration probes at minutes 4, 9, 14 and 20 of each hour. The separate failure review starts at minute 25. Install the additive `checks.sql`, `checks-history.sql` `review.sql` and `framework.sql` migrations in that order. The reviewer reads private `osf_framework_pending`, `osf_review_run`, `registry_checks` and the scheduled history. Compare actual tool outcomes and diagnostics as well as check results. Audit gaps in either stream. The rolling history holds seven days. A missed or stale signal is unverified.

* Use the `total` rows for the number of unsuccessful non-test tool calls. The other rows describe overlapping observations. Tool outcomes and diagnostics retain separate traffic classes. Transport rejections may have a diagnostic without a tool call. Check failures can include incorrect content in an otherwise successful response.
* Diagnose new failures immediately. For each distinct failure add a deterministic regression case that fails before the fix, passes after it and runs in CI. For identical recurrences rerun that test and add coverage for any new variation. If the original inputs were never retained, use a sanitized equivalent and state the limitation. Assert rejection and valid recovery for necessary denials. Never test with private content or write research data.
* Verify CI, the actual deployed artifact, the live affected route, and test exclusion before closure. Keep unresolved signals open. Record the captured signal, observed count and a short test/commit reference using bound parameters. Never acknowledge a later count that arrived while working. A pre-monitor baseline is historical context only.
* Record the review time and remaining signal groups after a successful scan. Preserve all raw counters. Never report a healthy service based solely on an empty queue.

```sql
SELECT * FROM osf_framework_pending ORDER BY day,source,client,operation;
-- Per verified signal only
INSERT INTO osf_reviewed(signal,reviewed,evidence) VALUES (?,?,?)
ON CONFLICT(signal) DO UPDATE SET
  reviewed=excluded.reviewed, evidence=excluded.evidence, checked_at=CURRENT_TIMESTAMP
WHERE osf_reviewed.reviewed < excluded.reviewed;

INSERT INTO osf_review_run(id,checked_at,pending_groups)
VALUES(1,CURRENT_TIMESTAMP,(SELECT COUNT(*) FROM osf_framework_pending))
ON CONFLICT(id) DO UPDATE SET
  checked_at=excluded.checked_at,pending_groups=excluded.pending_groups;
```

## Hourly integration review

For each error, compare the private `failure_hourly` rows by UTC hour, client, kind,
operation and reason. The breakdown overlaps the daily counts. It starts with collector
1.2.8. The internal scheduled gateway checks use verified QA from 1.2.9 onward.
Report account evidence separately from anonymous requests, verified QA and possible
automation. Never attribute an older event using a later probe. Never dismiss an error
solely on the basis of a crawler or browser hint. For Projects use the masked route,
actor, hint and reason from the Render access log when present. A sign-in attempt
does not establish a completed login. Keep anonymous and unclassified failures visible.

At every review, inspect all scheduled results since the last completed scan with overlap. Reconcile the current catalog and deployment inventory. Include new integrations when they ship. Every new release must supply an excluded read-only probe, a deterministic offline test, a known failure and recovery case, a private receipt and explicit limits on what was tested.

* Check the registry and all four groups from `framework.mjs`. Match names as well as counts. Investigate gaps immediately, including a missing latest result or an empty history for a deployed route. A missing result is never a pass. Compare with failure counters and check the affected route over HTTPS.
* Check Projects readiness, sign-in page, privacy-safe Render response codes and deployment revision. Exercise GitHub, Harvard Dataverse, Zenodo and NYU through the actual Projects adapters with public fixtures in a disposable local workspace. Check private OAuth, automatic restoration and file access separately using authorized test evidence. Never retry a live write or reset an owner session.
* Run `python3 -I -B analytics/provider_checks.py` for Zenodo and EU, OpenAIRE, Tokyo, Kyoto, the API Kit and OpenOSF public file metadata. For maintainer QA include `--pku` to check one published Peking University citation by exact DOI. Stop on a challenge, throttling or unavailable service. No automated retries, file access, enumeration or privileged calls. Test both editors in sandbox mode only. Verify native app results and the dashboard access boundary. Keep offline coverage for local packages, prototypes, unavailable hosts and restricted operations. Respect upstream backoff.
* Use the same per-defect test, fix, deployment, verification and acknowledgment rules for every integration. Keep failed and unverified results distinct. Carry unresolved failures forward even after the next check passes. Never persist payloads, identifiers, credentials or free-form provider errors.

Additional reviewer checks can use the same history table with fixed labels prefixed by `projects-`, `provider-` or `native-`. Bind the name, UTC hour modulo 168, actual ISO UTC time, phase (adapter, sandbox or offline), HTTP code (0 when none), and fixed result (pass, http, network, schema, protocol, content or unverified). Use the first result per hour and never overwrite it on retry. Record the successful recovery as evidence in the review ledger.

## Public page and release file review

Use `analytics/site_checks.py` with the downloaded bytes, status and the exact Site build in memory. Use `html=True` only for public HTML pages. Scripts, ZIP archives and other release files require an exact match. A `review-script` result is a discrepancy, never an automatic pass. Confirm the deployment, verify all original page bytes and required links, and independently identify the inserted script before recording evidence. Leave unfamiliar changes unresolved. Stop on throttling or access challenges. Do not execute, remove or bypass hosted controls.

### Institution-specific regression coverage

Review the named institutions against the actual catalog and each exact source
revision. The same identity, refusal, recovery, and receipt rules apply to
every row. Keep the Projects and Research Add-on Factory checks coordinated.
A public citation probe does not qualify signed-in access, a write, a native
client, or a production release. Do not call a university directly when its
prototype is restricted to an indirect index.

| Institution | Qualified check and regression suite |
| --- | --- |
| Harvard Dataverse | Projects pinned public version, refresh and correct public file links; pinned Projects runner and storage/reopen/retry regressions. Private restoration separately verified by authorized owner evidence. |
| NYU UltraViolet | Projects exact public record and fixture tests; feature branch direct InvenioRDM prototype uses the separate fixed public DOI fixture and its regression suite. Share the host's cooldown. |
| University of Virginia | Feature branch exact public LibraData citation and release 1.0, ranked-result identity and recovery tests. |
| Virginia Commonwealth University | Feature branch OAI-PMH Identify only; require repository identity and reject errors/duplicate Identify elements. Never harvest records through this check. |
| University of Tokyo, Kyoto University | Main indirect OpenAlex fixed work ID, repository-specific source and landing link. Test malformed locations, wrong IDs and valid recovery for each. No direct repository traffic. |
| Peking University | Main maintainer-only exact public citation and published release, one fixed lookup, no fallback. Public download and application execution remain disabled. |

Run the exact feature branch's `addons/zenodo/test_institution_qa.py` as part of
its offline suite. Its one-shot `institution_qa.py --live --provider NAME`
accepts uva, vcu, nyu and zenodo-sandbox. Use a fresh eligible window, read only,
record fixed receipt labels such as provider-invenio-nyu, and honor a sanitized
retry_not_before returned with a throttle or unavailable response. Omit a call
if its exact case was already verified in that window. Stop on backoff, never
switch clients to bypass it. Add newly qualified institutional paths at launch.

The public international beta is a local download with an explicit PKU gate.
Build a new archive from the verified main source using
`python3 -I -B scripts/build_international_beta.py --commit EXACT_SHA --output NEW_VERSION.zip`.
The offline suite tests its actual extracted adapter, checksum manifest, PKU
refusal and Tokyo/Kyoto provenance. Keep historical archive URLs and bytes
immutable. Before changing the current Site download link, collect current eligible public
provider evidence from the verified candidate in the ordinary hourly probe:
`python3 -I -B analytics/provider_checks.py --pku --international-beta NEW_VERSION.zip --source-commit EXACT_SHA`.
It matches the archive to a fresh deterministic build before importing any
member; its four public profiles use that exact checkout, while PKU remains
maintainer-only in the separate source subprocess. Do not run the same provider
checks again in the window. Then compare the exact published archive and verify
the release page and download. Keep the public PKU gate in every build.

### Recovery and throttling

For an eligible check only, use curl 7.84+ with the one-shot registry and
recovery scripts. Their CLI suppresses response details, stops on HTTP
throttles and recognizes a tool throttle inside a successful HTTP envelope.
Keep any safe UTC `retry_not_before` in the private checkpoint and supply it
as `--not-before ISO_UTC` on the affected probe. With provider_checks.py use
`--osf-not-before ISO_UTC` for the shared OSF API Kit and file metadata pair,
including when checking a candidate archive. Preserve the original failure
and treat skipped_cooldown as unverified. If there is no usable deadline, defer
to the next eligible regular review. Respect any longer or shared cooldown
and increase backoff after recurrence. Never retry within the run.

Pass the latest safe UTC deadline for each affected host to the next provider
check. Use `--openalex-not-before` for either Tokyo or Kyoto,
`--zenodo-not-before` for either public Zenodo profile, `--openaire-not-before`
for OpenAIRE, and `--pku-not-before` for the restricted citation. The last
option does not enable PKU. Keep the sandbox deadline separate from public
Zenodo. Store only fixed labels, statuses and UTC deadlines. Save the sanitized
result before starting other checks, including when the runner exits nonzero.

A corrected registration must match the exact record, type and canonical API
URL, have a nonempty title, be unwithdrawn and agree with the text result.
Only a separate approved native test can establish native client recovery.


## Finder branding gate (2026-12-20)
Every existing and new Finder must meet the [50/50 green-and-silver owl standard](../marketing/finder-logos/README.md). For packaged builds run the static branding check against the actual release package before publication. For App-backed editions independently verify the actual presentation in the authorized app/publisher editor; source or package approval is not a substitute. An unreviewed or mismatched icon blocks release. Preserve previously published immutable releases and all existing analytics, privacy, native QA, and approval gates.
