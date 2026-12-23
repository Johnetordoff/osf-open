# Science institution Finder qualification — 2026-12-20 UTC

## Verified API evidence for wave 1

The successful PR #83 workflow run 50587158190 (head
914e1cf8a9d88e0cacc0da90a23ec3d07d7a6530) supersedes the earlier ScienceBase
network error. All three jobs completed successfully; source PR #83 merged.
These are real public read-only API results, not native ChatGPT tool calls.

| Scope | Exact-record fixture | Additional discovery result | Result |
|---|---|---|---|
| earthdata | C1214470488-ASF, Sentinel-1A Single Look Complex Product, v1 | Same collection | PASS, 2 calls |
| sciencebase | 58f7fadae4b0b7ea5451fc5c, marine bird vulnerability data | 5f8764f782cebef40f1ab181, Coastal Connecticut | PASS, 3 calls |
| osti | 1846021, PVDAQ public datasets, DOI 10.25984/1846021 | 3674462, photovoltaic resilience slides | PASS, 3 calls |

Evidence: https://github.com/Johnetordoff/osf-open/actions/runs/50587158190
UTC completion 05:41:02–05:41:05. No additional calls warranted this window.

## Wave 2 first four institution scopes

Operator must reconcile the shared DataCite quota with existing QA before
each request. Do not launch another operation while another job uses the host
or during a cooldown. Run separately, in this order, at eligible windows:

- Smithsonian: `python3 institution_smoke.py smithsonian exact --not-before VERIFIED_UTC_DEADLINE`.
- Crick: same command with `crick`.
- Janelia: same command with `janelia`.
- USDA: same command with `usda`.

After each provider's exact pass, run its separate `search` phase when eligible.
Compare an independently verified returned ID/title/DOI with the search
receipt, including version if present. If an exact search identity is not yet
verified, remain unqualified. One request per process, no retry, no secrets.
A 429/503 records a conservative shared cooldown; preserve any longer existing
deadline and increase recurrence cooldown. A skipped or failed result is not a
pass. Public API success is not native ChatGPT success.

## Review preparation

`review-candidates.json` contains **drafts**, not a submission package:
seven independent products with supported listings, five positive cases and
three negative/no-call cases each. All 56 cases require native review execution.
The publisher and country preferences are already known from the existing
catalog but the actual verified identity and targeting must be checked in the
publisher portal for these exact releases.

Do not rename these into official institution products or guess their
public endpoints. The shared local stdio prototypes need independently scoped
public HTTPS MCP connections, confirmed actual data practices and
source-specific privacy-preserving analytics per the repository release gate,
verified listing website/support/privacy/terms URLs, icons, a verified native
demo per product, and portal connection/scans/identity/attestations before
submission. The owner must handle required legal attestations; no new
paid services are authorized. Do not duplicate a private listing.

No public approval submission, approved release, or publication is verified.
