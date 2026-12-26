# Exact plugin measurement and customer feedback — candidate

Proposed additive upgrade, not a production release. Reuse the existing owner-private console, collector, incident register, feedback form and support channels. Zero additional spend; preserve offline/anonymous use and all release approvals.

## Measurement contract

- Stable catalog plugin ID and requested platform label rather than the shared host. First implementation covers only allowlisted Finder gateway calls at `/finder/<plugin>/mcp/<platform>`. Normal, QA and crawler traffic separate; actual tool outcomes, coarse latency buckets and protocol failures.
- Do not add these overlapping counts to domain aggregates. Unobserved direct/native routes, local installs and offline use are **unknown**. No historical reallocation from shared hosts. No inference of people or installs from requests.
- Dashboard data is unavailable after a failed read or missing migration. No observations does not imply no users. Telemetry failures never block research. No raw prompts, records, emails, IPs or IDs. Existing consent and retention rules remain unchanged.
- Follow-up: reconcile exact catalog IDs and distributed versions; qualify trusted native instrumentation, keep gateway vs native coverage separate and avoid double counting. Add product-specific opt-in user measurement where supported; never instrument offline silently.

## QA acceptance per plugin and release

| Check | Required evidence |
|---|---|
| Package/install | Exact version and shipped config; native client connects and discovers tools |
| Functional | Known public search and independent lookup of the same record; verify ID, title, source authors and canonical URL; actual advertised workflow |
| Negative | Invalid input, unavailable source, timeout/rate limit, bounded recovery; reject unsafe input |
| Correctness | Metadata vs full text, provenance, citation match and scope |
| Publisher | Correct provider and permissions; deterministic validation and authorized disposable sandbox only; never test by publishing in production |
| Offline | Meaningful supported offline workflow; honest unavailable capabilities |
| Regression | Deterministic test and CI; exact deployed route/version receipt once release authorized |
| Feedback | Public support link and voluntary feedback; never required for using tools |

Use pass/fail/blocked/cooldown/unverified and record the exact failed test, remediation and receipt in the existing incident board. HTTP 200 alone is not a pass. Honor existing admission budgets, cooldowns, privacy and publication gates. No repeated live probes. Never label unanswered checks passed.

## Feedback & triage

- Existing voluntary helpfulness form with fixed categories, separate QA, short retention. Add exact plugin selection as a separately reviewed enhancement; the current feedback form is not plugin-attributed.
- Candidate public GitHub issue form: exact plugin, client/version, category, public/synthetic example. Public warning; no private research or credentials.
- Link both from support documentation and listings when permitted. Do not fabricate private support addresses or claim unverified delivery channels.
- Review new feedback with existing QA incidents. Deduplicate by plugin/version/category, prioritize verified correctness and access problems, assign status, test and verify corrections. Report sample size with helpfulness; missing feedback means unknown satisfaction.
- Daily owner-private consolidated reporting: exact catalog coverage, observed calls and successes, technical failures, last functional test, unresolved incidents and verified user feedback; label coverage gaps.

## Rollout

1. Run offline candidate tests and existing regression suites; demonstrate shared-host separation, excluded QA/crawlers, bad-route rejection and unavailable stats.
2. Confirm free D1/Worker headroom; apply additive `plugin-metrics.sql` before deploying collector. No spend or plan upgrade. Verify using excluded synthetic QA only; confirm non-QA counts unchanged by tests.
3. Deploy owner-private dashboard only after qualification; check mobile and authorization. No production publish or endpoint changes without approval. Roll back collector/dashboard code if necessary; preserve additive table.
4. Follow with direct/native coverage, per-plugin feedback vote selection and support link updates.
