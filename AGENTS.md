# AGENTS.md — OSF Open

## Scope and entry points

This is an independent public research-tools repository, not the official OSF backend. Read [README.md](README.md) first, then the guide matching your task:

| Area | Source / entry point | Guide |
| --- | --- | --- |
| Original public MCP | `server.py`, `osf_api.py`, `chatgpt/` | [README](README.md), [install](clients/INSTALL.md) |
| Study Ledger | `study-ledger/server.py`, `study-ledger/osf_api.py` | [Study Ledger](study-ledger/README.md), [platforms](study-ledger/docs/PLATFORMS.md) |
| Anonymous API Kit and package | `osf_read.py`, `osf_check.py`, `openosf_public.py`, `openosf/public.py` | [CHECKS](CHECKS.md), [public clients](PUBLIC-CLIENTS.md), [API Kit agent guide](api-kit/AGENTS.md) |
| File client | `openosf/cli.py`, `api.py`, `models.py`, `session.py`, `policy.py`, `oauth.py` within `openosf/` | [OPENOSF](OPENOSF.md) |
| Provider add-ons | `addons/zenodo/` | [prototype](addons/zenodo/README.md), [sandbox](addons/zenodo/SANDBOX.md) |

## Working rules

- Keep the public tool distribution anonymous, read-only and separate from protected file operations. Preserve host allowlists, bounds, pagination, and privacy constraints.
- Read relevant tests and existing component-specific instructions before edits. Prefer the Python standard library; do not add runtime dependencies casually.
- Never expose tokens, private records, signed links or user-provided manuscript content. Use synthetic fixtures and public identifiers.
- Do not conflate a DOI or record link with methodological adherence. Cite canonical records, versions, dates and uncertainty; distinguish metadata from manuscript evidence.
- Live mutations require explicit authorization, the correct environment, verified role/scope and a disposable sandbox. Never automatically retry uncertain writes. Never publish to production as a test.
- Preserve upstream attribution, pinned releases, checksums, and provenance. Rebuild release archives only when intended; do not casually change generated artifacts.

## Current product-family naming (owner 2026-12-20)

The independent Open Scholarship Framework has three product families: **Study Ledger** (flagship research organization, including its research-comparison tools), **Finders** (optional discovery plugins) and **Publishers** (optional, provider-authorized publishing/deposit plugins). Finders/Publishers can be used independently or with Study Ledger projects. A project is a workspace, not a separate product brand. OSF Open remains this public integrations repository and existing technical identifiers/releases remain stable. The public Study Ledger MCP component stays read-only; this naming consolidation is not proof of combined deployment or new write permissions. Follow the [brand catalog](marketing/BRAND-CATALOG.md) and existing review gates; coordinate changes with the owning release maintainer rather than creating duplicate workstreams.

## Framework-wide branding

Follow the [brand catalog](marketing/BRAND-CATALOG.md) and the [Finder logo release gate](marketing/finder-logos/README.md) for every new or revised user-facing OSF product and Finder. Use the approved owl parent brand, preserve third-party motifs and maintain independent identity. Distinguish verified website, packaged and native directory presentation; never claim one from another.

## Release analytics

Before a new OSF plugin or client release follow the [mandatory analytics gate](analytics/RELEASE_GATE.md). Check each real packaged configuration, confirm the platform-specific live endpoint and native-client workflow; preserve local/offline and prior versions. Do not claim user totals from anonymous calls or spend more money.

## Verification from repository root

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m unittest discover -s client_tests
(cd study-ledger && python3 -B -m unittest discover -s tests -v)
(cd addons/zenodo && python3 -B -m unittest -v test_zenodo test_sandbox_deposit)
node --test chatgpt/worker.test.mjs
```

Use Python 3.12+ and the documented Node version for worker tests. Start with the smallest relevant offline suite. For live tests follow the exact guide and its environment rules; capture the commit, target, commands, actual test counts, and sanitized outcomes. Never label simulated, skipped or failed network checks as live passes. Report unverified functionality explicitly.

## Handoff

Summarize changed paths, why they changed, tests actually run, remaining gaps, and any release impact. Keep support issues free of sensitive data. See [LICENSE](LICENSE) for software terms.
