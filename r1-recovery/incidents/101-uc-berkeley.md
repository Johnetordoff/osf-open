# 101 · UC Berkeley

**On hold: refused.** The tool for Dryad data with a Berkeley author is built and passes its offline tests. On 23 December 2026 Dryad answered its first live search with HTTP 403, and we stopped. The likely cause is the internet address of our test environment, which other programs share. The tool is switched off until Dryad agrees and the project owner lifts the hold.

## What failed

- **No request for this university was on record before 23 December 2026.** In the project's queue of 20 December it is number 7 of 22: "Verify institution-scoped Dryad records; no unscoped duplication" ([queue](https://github.com/Johnetordoff/osf-open/blob/9a223d110ac9c2a80416379b64d98c0f648f7bde/institutional-finders/QUEUE.md#L13)).
- **21 December: left for later.** The tracker named it last in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say which holds, or whether that means Berkeley.
- **23 December, 22:15:09 UTC: refused.** The first search of our live check answered HTTP 403, as plain text. The check stopped there. Dryad's robots.txt, read four minutes earlier, leaves the address open ([receipt](../receipts/101.json)).

## Root cause

Before 23 December 2026 the project's Dryad tool had no Berkeley version. That waited for a sure way to keep results to Berkeley. Now there is one: the tool names the university's own identifier in every search and checks it in every record. Dryad then refused its first search with HTTP 403. The likely cause is the shared internet address of our test environment: Dryad's [public code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/config/initializers/rack_attack.rb#L67-L128) sends this kind of answer to addresses that it has blocked, whatever the program calls itself. The project's general Dryad Finder passed search and lookup the same day from another address, before our refusal ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549), line `pass dryad complete`) and after it ([run 51465151354](https://github.com/Johnetordoff/osf-open/actions/runs/51465151354), line `pass local-dryad complete`). Both runs as a whole are marked failed because of other repositories, and neither had a filter for a university.

Confidence: medium. To confirm: Dryad says why it refused the search.

## Correction

The tool searches Dryad directly, limited to Berkeley.

Built: `uc_berkeley_research_data_search` and `uc_berkeley_research_data_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Dryad, through [its contact form](https://datadryad.org/contact) or help@datadryad.org, why it refused the search and whether this tool may use it. When Dryad agrees and the project owner lifts the hold, run one live check. If Dryad says no, stop. The owner also says whether data by Berkeley authors counts as Berkeley's own.

## Live check

- **23 December 2026, 22:11:12 UTC, one request.** We asked Dryad for its robots.txt. It leaves the address of the search open and asks for 5 seconds between requests. HTTP 200.
- **23 December 2026, 22:15:09 UTC, no pass with an earlier version.** 1 request, last answer HTTP 403. Not shown: known record found by search, same record by lookup, second page, title on the public page.

Every request, with its time, address and HTTP status: [receipts/101.json](../receipts/101.json). The text of the answers is not kept there.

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
| Public page | `https://datadryad.org/dataset/doi:10.xxxx/yyyy` ([official](https://api.datacite.org/dois/10.5061/dryad.51c59zws0)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Dryad serves many universities. Every search carries this university's identifier. A lookup succeeds only if an author of the dataset carries it too. So a result means "a Berkeley author", not "deposited by Berkeley".

**Other sources.** eScholarship holds Berkeley's articles and theses. It offers programs no title or full-text search, but our tool for the other UC campuses would fit it with one more entry in the settings. The Library Dataverse holds licensed data behind a sign-in, so it does not fit. The project's list for depositing also names the [Berkeley Law Scholarship Repository](https://lawcat.berkeley.edu/collection/Repository). We did not look at it. An index is no substitute here. On 23 December the project built a Finder for this campus on OpenAlex and dropped it 27 minutes later, because the source there holds the DOIs of many publishers ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/OPENAI-HANDOFF.md#L32)).

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- "Anonymous users of the API are limited to 30 requests per minute, and are not allowed to download data files." ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/openapi.yml#L8))
- "Searches do not require authenticated access" ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/documentation/apis/search.md#L9))
- robots.txt closes `/search`, `/downloads`, `/share` and `/pots` to all programs and asks for 5 seconds between requests. It leaves `/api/v2`, which the tool uses, and `/dataset` open. We read it on 23 December 2026. ([official](https://datadryad.org/robots.txt))
- Terms (updated May 20, 2025): users are "allowed and encouraged to reuse Datasets", but not "in any manner that would impair Dryad's services to others". ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/app/views/stash_engine/pages/_terms.html.md#L95))
- Requests that look like an attack, for example for a .php page, get the sender's internet address blocked for a month. A blocked address gets HTTP 403 as plain text for every request to the application, whatever the program calls itself. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/config/initializers/rack_attack.rb#L67-L109))
- Dryad's published settings for its test servers send /search and /downloads to a human check (Anubis), and send /api/v2 searches and /dataset pages straight to the application. The live server's own settings are not published, so watch for a check page, which would answer with status 200. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/documentation/external_services/datadryad.org.conf#L101))
- Contact: help@datadryad.org, the address that library guides give. ([outside source](https://guides.temple.edu/dryad))

## Still open

- Which rule refused us, and until when? Dryad's code blocks an address for up to a month after requests that look like an attack, and other programs may have used our address before us.
- Does the project owner accept data by Berkeley authors as Berkeley's own? The owner's queue of 20 December names this source, but on 21 December the project noted for Dryad: "Affiliation is not campus repository proof" ([tracker](https://github.com/Johnetordoff/osf-open/issues/112#issuecomment-7907895063)). If not, Berkeley needs another source.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
