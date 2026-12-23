# Institutional Finder development cohort (22 products)

The owner-approved queue is in QUEUE.md. Four candidates have a shared bounded public metadata MCP runtime, with separate tool namespaces, fixed repository origins, independently generated manifests and skills. The other 18 queue entries have no direct API adapter here. Nine of the 22 entries overlap the earlier university cohort. CaltechDATA is one product with an additional adapter. See the reconciliation in [QUEUE.md](QUEUE.md) before counting products.

## Build and offline verification

From this directory, using Python 3.12+ and Node 22+:

    python build.py /tmp/institutional-finder-dev
    python -m unittest -v test_candidates

The offline tests cover the queue, generated tools, privacy, pagination and provider failures for each candidate, including the unqualified ones below. The harness launches each local MCP entry point with a simulated clock and a fetch stub. It checks that 15 invalid inputs per profile make zero provider requests, uses different records on page two, and checks 429 cooldowns, redirects, oversized responses, unpublished records and mismatched identifiers.

## Interpreting results

- Search returns verified records plus the page's `count`, `omittedCount` and `warnings`. The latter two describe entries dropped for invalid metadata, duplicate identity or repository mismatch. A nonempty page with no verifiable entries raises an error. A genuinely empty page returns an empty result list.
- `reportedTotal` is the provider's count before filtering. `totalIsExact` indicates whether the reported value is exact. A lower bound can establish that more results exist. It cannot establish that you reached the last page. A null `hasMore` means the next page remains unknown.
- Dataverse searches explicitly request published datasets and exact lookups require a released version matching the requested DOI. CaltechDATA and Northwestern Prism require a published public record and their own DOI scope. Cross-institution fixtures verify rejection and recovery. Missing creator counts and file restrictions stay unknown. Only the source can confirm the terms of reuse.

## Unqualified candidates

[`unqualified.json`](unqualified.json) holds four candidates that have never been run against their provider. They are left out of the default build, the queue and the live smoke test, and must not be published yet. Build them for local review with:

    python build.py --unqualified /tmp/unqualified-finder-dev

| Campus | Candidate | What it searches | Commit | Before it can qualify |
| --- | --- | --- | --- | --- |
| 024 | `finder-for-ecu-scholarship-direct` | The ScholarShip, DSpace 7+ REST | `75101a2` | Lift the hold in issue #104, then one live search and lookup. |
| 007 | `finder-for-boston-college-dataverse` | Boston College collection in Harvard Dataverse | `434c1cf` | One live search and lookup, and the source page check. It covers research data only. `ur.bc.edu` answered 403. |
| 132 | `finder-for-umaine-specto` | Specto, Primo VE view `01MAINE_INST:DigCol` | `fb2769f` | `tab` and `scope` values, then a live check of the response shape and of which campuses the view includes. Journals are deferred. |
| 095 | `finder-for-tulane-digital-collections` | Digital Collections, Primo VE view `01TUL_INST:Tulane` | `1d484c9` | `tab` and `scope` values, then a live check of the response shape. |

Lehigh (042) uses the existing OpenAlex package. Its identifier decision is in [`university/identifiers.json`](../university/identifiers.json).

- **Primo VE:** both candidates send no request and return an error until `tab` and `scope` are set. Both values appear in the browser's address bar after a search in that view. The response fields in `runtime/primo.mjs` come from general Primo VE knowledge and have not been compared with a reply from either library.
- **Author names:** names are returned exactly as the repository supplies them. A name that is unsafe to display is left out and `authorCount` still shows the supplied count. Roles are not interpreted.
- **Tulane MODS:** `runtime/mods.mjs` reads MODS 3 by namespace, whatever prefix the file uses, and refuses DTDs. Only names with a stated author or creator role become authors. All others are returned separately with their roles. It was tested on synthetic records and on two Stanford MODS records, not on a Tulane record. It is not connected to search because the public address of Tulane's Staff View XML is unconfirmed.

Live checks need the owner's authorization and share the limit of 20 provider requests per rolling hour and five per host.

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
