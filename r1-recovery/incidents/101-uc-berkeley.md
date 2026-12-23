# 101 · UC Berkeley

**Built, not checked live.** The tool for Dryad data with a UC Berkeley author is built and passes its offline tests. The live check has not run yet. The tool covers datasets with at least one Berkeley author. Dryad does not say which university deposited them.

## What failed

- **No request for this university was on record before 23 December 2026.** In the project's queue of 20 December it is number 7 of 22: "Verify institution-scoped Dryad records; no unscoped duplication" ([queue](https://github.com/Johnetordoff/osf-open/blob/9a223d110ac9c2a80416379b64d98c0f648f7bde/institutional-finders/QUEUE.md#L13)).
- **21 December: left for later.** The tracker put it last, with the condition "resolve known source holds first" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It names no hold.

## Root cause

No Berkeley version of the Dryad tool was ever built. It waited for a sure way to keep results to Berkeley. Dryad itself is not the obstacle: the project's general Dryad Finder passed search and lookup on 23 December ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549)). That run had no filter for a university.

Confidence: medium. To confirm: One live search and one lookup limited to Berkeley.

## Correction

The tool searches Dryad directly, limited to Berkeley.

Built: `uc_berkeley_research_data_search` and `uc_berkeley_research_data_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. Nothing was sent to this site yet.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Forest manual snow water equivalent measurements at the Central Sierra Snow Laboratory](https://datadryad.org/dataset/doi:10.5061/dryad.51c59zws0), with the search "snow water equivalent Sierra"
- [Wildfires increasingly threaten oil and gas wells in the western United States with disproportionate impacts on marginalized populations](https://datadryad.org/dataset/doi:10.6078/D1K12N), with the search "wildfires oil gas wells"

## Repository and search

| | |
| --- | --- |
| Official repository | [Dryad, records with a UC Berkeley author](https://datadryad.org) ([official](https://researchdataportal.berkeley.edu/faq-page)) |
| Software | Dryad's own software, API v2 ([its public source code](https://github.com/datadryad/dryad-app)) |
| Search | `GET https://datadryad.org/api/v2/search?q=snow+water+equivalent+sierra&affiliation=https%3A%2F%2Fror.org%2F01an7q238&per_page=5&page=1` ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/openapi.yml#L814)) |
| Exact record | `GET https://datadryad.org/api/v2/datasets/doi%3A10.5061%2Fdryad.51c59zws0` ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/openapi.yml#L14)) |
| Public page | `https://datadryad.org/dataset/doi:10.xxxx/yyyy` ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/app/views/stash_datacite/resources/_show.html.erb#L1)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Dryad serves many universities. Every search carries this university's identifier. A lookup succeeds only if an author of the dataset carries it too. So a result means "a Berkeley author", not "deposited by Berkeley".

**Other sources.** eScholarship holds Berkeley's articles and theses, but offers programs no title or full-text search. The Library Dataverse holds licensed data behind a sign-in, so it does not fit.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- "Anonymous users of the API are limited to 30 requests per minute, and are not allowed to download data files." ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/openapi.yml#L8))
- "Searches do not require authenticated access" ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/documentation/apis/search.md#L9))
- robots.txt: Disallow /search, /downloads, /share and /pots; Crawl-delay 5. /api/v2 and /dataset are not disallowed. Use the API, never the /search web page. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/robots.txt))
- Terms (updated May 20, 2025): users are "allowed and encouraged to reuse Datasets", but not "in any manner that would impair Dryad's services to others". Contact: help@datadryad.org. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/app/views/stash_engine/pages/_terms.html.md#L95))
- Addresses that look like an attack (for example containing .php or wp-admin) get the sender blocked for a month after one hit. Never pass unchecked user text into the address path. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/config/initializers/rack_attack.rb))
- Dryad's published settings for its test servers send /search and /downloads to a human check (Anubis), and send /api/v2 searches and /dataset pages straight to the application. The live server's own settings are not published, so watch for a check page, which would answer with status 200. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/documentation/external_services/datadryad.org.conf#L101))

## Still open

- Does the project owner accept data by Berkeley authors as Berkeley's own? The owner's queue of 20 December names this source, but on 21 December the project noted for Dryad: "Affiliation is not campus repository proof" ([tracker](https://github.com/Johnetordoff/osf-open/issues/112#issuecomment-7907895063)). If not, Berkeley needs another source.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
