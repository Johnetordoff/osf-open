# Institutional Finder development cohort (22 products)

The owner-approved queue is in QUEUE.md. Four candidates have a shared bounded public metadata MCP runtime, with separate tool namespaces, fixed repository origins, independently generated manifests and skills. The other 18 are research/adapter backlog entries, not implemented releases.

## Build and offline verification

From this directory, using Python 3.12+ and Node 22+:

    python build.py /tmp/institutional-finder-dev
    python -m unittest -v test_candidates

The fixture test generates and launches each distinct local MCP entry point, exercises initialize/tools/list, public search and exact record, cross-origin/secret/unknown-tool rejection, mismatched identity and unpublished results. It does not contact a repository.

## Sources and qualification

- Yale Dataverse: https://researchdata.yale.edu/yale-dataverse-quick-start-guide ; public fixture candidate DOI 10.60600/YU/7XU4QB from https://dataverse.yale.edu/dataset.xhtml?persistentId=doi%3A10.60600%2FYU%2F7XU4QB
- UCLA Dataverse: https://www.library.ucla.edu/help/services-resources/ucla-dataverse/ ; DOI authority per https://github.com/IQSS/dataverse-installations/blob/main/data/data.json ; candidate DOI 10.25346/S6/ZSW7UN (requires exact live metadata check).
- Dataverse API documentation: https://guides.dataverse.org/en/latest/api/search.html and https://guides.dataverse.org/en/latest/api/native-api.html
- CaltechDATA: https://software.library.caltech.edu/caltechdata_api/ ; InvenioRDM migration evidence and sample public record at https://data.caltech.edu/records/872we-3hn80 ; REST endpoint documented at https://www.re3data.org/repository/r3d100012384.
- Berkeley scopes Dryad to institutional records; https://researchdataportal.berkeley.edu/faq-page. Princeton must use current Data Commons rather than DataSpace; https://datacommons.princeton.edu/discovery/about.

Northwestern Prism: official public record https://prism.northwestern.edu/records/y6xxv-wsh49; dedicated InvenioRDM origin and DOI scope 10.18131. Offline fixture qualification only; no upstream claim yet.

The initial CaltechDATA, Yale and UCLA cohort passed eight anonymous live retrieval/search tool calls in https://github.com/Johnetordoff/osf-open/actions/runs/50587758838. QA calls are not real-user adoption. Their private hosted candidates were deployed with isolated quality tables; native calls, persisted production events, central dashboard and directory approval remain unverified. The generated local manifests are preliminary, with no icon files or final listing. Before packaging, add and verify separate light/dark branding, provider terms, actual anonymous request shapes, exact public record provenance, native client workflows and the mandatory analytics/RELEASE_GATE.md (including platform routes, privacy, and free tier). Keep writes disabled. Do not modify established Finder versions.
