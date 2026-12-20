# Google Finder native-client qualification — 2026-12-20

Source: pinned repository commit `149eba8e60195dd2a96a32b29ae03a02d10938e6`. Recovered 91 files for the seven existing packages and checked each Git blob SHA. Built complete local development candidates using the corrected stager. No model API calls or additional spend.

## Actual CLI tests

- Gemini CLI 0.74.1: installed/enabled all seven Finder packages in a disposable profile. `gemini mcp list` reported every local stdio server **Connected** on the final candidate packages.
- Google Antigravity 1.6.1: official installer verified SHA-512. Installed all seven final candidates into a disposable profile. Native `agy plugin list --json` confirmed all enabled, each with one skill and one bundled MCP server. The global MCP list is not evidence of bundled plugin runtime connection.
- Agy validator: five candidates had zero findings; Harvard Dataverse and University Repositories had namespace-length warnings. All their actually discovered names fit the 64-character bound (63 and 58 respectively). Keep the warnings visible for review; do not tell a publisher there were zero warnings.
- Study Ledger 0.3.2: native Gemini CLI installation/remote MCP Connected; native Antigravity strict validation and installation passed. Dedicated HTTPS discovery passed earlier. No model-driven persona walkthrough or partner-directory listing is established.

## Public metadata lookup from the installed Antigravity package runtime

One bounded search and exact identity/title lookup after a missing-input rejection, with no provider retries. These are actual installed stdio runtime checks, not model prompts or adoption.

| Finder | MCP tools | Qualified maximum length | Search + exact lookup |
|---|---:|---:|---|
| Dryad | 5 | 39 | Unverified — provider/schema error |
| Figshare | 5 | 45 | Passed |
| Harvard Dataverse | 5 | 63 | Passed |
| Mendeley Data | 5 | 55 | Passed |
| PANGAEA | 5 | 43 | Passed |
| University Repositories | 3 | 58 | Unverified — index rate limited; no retry |
| Zenodo | 6 | 46 | Passed |

All 25 configured website/support/privacy/terms URL probes returned HTTP 200, but status alone does not qualify policy content, access mode, link correctness or localized/native UI. No external usage was measured. Local candidates deliberately remain unmeasured.

## Generated cohorts

Used the pinned local generators: 29 university, 10 European and 4 institutional build variants. CaltechDATA is duplicated across cohorts; keep both isolated for reconciliation (42 distinct identities). All 43 packages staged and started their MCP servers, exposing read-only tools. 33 variants passed the 64-character Antigravity namespace constraint; ten remain on hold: Auckland ResearchSpace, Columbia Academic Commons, ETH Zurich Research Collection, Melbourne Minerva Access, Nairobi Research Archive, Penn ScholarlyCommons, Penn State ScholarSphere, Stanford Digital Repository, UBA Repositorio Digital and UNAM Tesis Digitales. These are discovery checks only, not native installs, live provider QA, or directory qualification.

Fix: preserve original runtime extension metadata in Google manifest, include license, use the native `mcp_config.json` with short server key `r`, retain canonical product names and bundled logos, and keep Gemini's explicit extension configuration. New checker evaluates actual tool discovery and qualified names without live lookups.

## Publication status and next step

Existing MCP registry entries remain active. Five successful provider candidates are highest priority, but new Google gallery or MCP Registry publication is not qualified: native model-driven persona/workflow, full public documentation/policy content, per-platform metrics coverage and review remain required. Do not bypass upstream cooldown, use paid models, claim any external people or publish unqualified local drafts. For the ten long names, design a reviewed platform-specific compatibility adapter preserving original product identity and source metadata rather than silently hiding tools. Follow both mandatory release gates.

## Follow-up: namespace fix for all 29 university builds

The ten earlier namespace holds are now resolved at the runtime-name level. An explicit Antigravity-only `--antigravity-tool-aliases` mode uses `repo_search` / `repo_record` for individual university packages. The canonical Gemini and other host tool names are unchanged. All 29 rebuilt university packages passed local initialization and discovery; largest qualified name is 59 characters. In all 29 profiles, the canonical and compact discovery schemas, descriptions and permissions matched exactly apart from tool names. The longest prior case, ETH Zurich Research Collection, was installed successfully in Antigravity; the generic validator still reports a potential future-length warning, but every current tool fits. The 14 existing university Node regressions, the additional compact-alias regression (invalid argument and unknown tool rejection), and four Python staging tests passed. This means the 43 generated variants now have no actual name-length fail (29+10+4); CaltechDATA remains one identity across two variants. Generated cohort native end-to-end QA, provider results, localization, branding and directory publication remain pending. No release override.
