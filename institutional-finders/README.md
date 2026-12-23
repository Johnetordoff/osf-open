# Institutional Finder development cohort (22 products)

The owner-approved queue is in QUEUE.md. Four candidates have a shared bounded public metadata MCP runtime, with separate tool namespaces, fixed repository origins, independently generated manifests and skills. The other 18 queue entries have no direct API adapter here. Nine of the 22 entries overlap the earlier university cohort. CaltechDATA is one product with an additional adapter. See the reconciliation in [QUEUE.md](QUEUE.md) before counting products.

## Build and offline verification

From this directory, using Python 3.12+ (standard library only):

    python build.py /tmp/institutional-finder-dev
    python -m unittest -v test_candidates

Six offline tests cover the queue, generated tools, privacy, pagination and provider failures for each candidate. The harness, fixture.py, launches each generated runtime.py with a simulated clock and a fetch stub. It checks that 15 invalid inputs per profile make zero provider requests, uses different records on page two, and checks 429 cooldowns, redirects, oversized responses, unpublished records and mismatched identifiers.

## Interpreting results

- Search returns verified records plus the page's `count`, `omittedCount` and `warnings`. The latter two describe entries dropped for invalid metadata, duplicate identity or repository mismatch. A nonempty page with no verifiable entries raises an error. A genuinely empty page returns an empty result list.
- `reportedTotal` is the provider's count before filtering. `totalIsExact` indicates whether the reported value is exact. A lower bound can establish that more results exist. It cannot establish that you reached the last page. A null `hasMore` means the next page remains unknown.
- Dataverse searches explicitly request published datasets and exact lookups require a released version matching the requested DOI. CaltechDATA and Northwestern Prism require a published public record and their own DOI scope. Cross-institution fixtures verify rejection and recovery. Missing creator counts and file restrictions stay unknown. Only the source can confirm the terms of reuse.

## Sources and qualification

- Yale Dataverse: https://researchdata.yale.edu/yale-dataverse-quick-start-guide ; public fixture candidate DOI 10.60600/YU/7XU4QB from https://dataverse.yale.edu/dataset.xhtml?persistentId=doi%3A10.60600%2FYU%2F7XU4QB
- UCLA Dataverse: https://www.library.ucla.edu/help/services-resources/ucla-dataverse/ ; DOI authority per https://github.com/IQSS/dataverse-installations/blob/main/data/data.json ; candidate DOI 10.25346/S6/ZSW7UN (requires exact live metadata check).
- Dataverse API documentation: https://guides.dataverse.org/en/latest/api/search.html and https://guides.dataverse.org/en/latest/api/native-api.html
- CaltechDATA: https://software.library.caltech.edu/caltechdata_api/ ; InvenioRDM migration evidence and sample public record at https://data.caltech.edu/records/872we-3hn80 ; REST endpoint documented at https://www.re3data.org/repository/r3d100012384.
- Berkeley scopes Dryad to institutional records; https://researchdataportal.berkeley.edu/faq-page. Princeton must use current Data Commons rather than DataSpace; https://datacommons.princeton.edu/discovery/about.

Northwestern Prism: official public record https://prism.northwestern.edu/records/y6xxv-wsh49; dedicated InvenioRDM origin and DOI scope 10.18131. Offline fixture qualification only; no upstream claim yet.

The earlier CaltechDATA, Yale and UCLA cohort passed eight anonymous live retrieval/search tool calls in https://github.com/Johnetordoff/osf-open/actions/runs/50587758838. The current patch has only been tested offline. QA calls do not measure adoption. Their private hosted candidates were deployed with isolated quality tables; native calls, persisted production events, central dashboard and directory approval remain unverified. The generated local manifests are preliminary, with no icon files or final listing. Before packaging, add and verify separate light/dark branding, provider terms, actual anonymous request shapes, exact public record provenance, native client workflows and the mandatory analytics/RELEASE_GATE.md (including platform routes, privacy, and free tier). Keep writes disabled. Do not modify established Finder versions.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
