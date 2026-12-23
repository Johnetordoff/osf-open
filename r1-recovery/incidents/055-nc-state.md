# 055 · NC State University

**On hold.** The tool for the NC State Repository is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

Not established. The project keeps no address, status code or date for this university, only the group hold. The library's terms say that automated activity which slows the site may be blocked. An earlier block is possible but not shown.

Confidence: low. To confirm: One permitted search. JSON with status 200 means nothing blocks us. A 403, 405, 429 or a check page confirms a refusal.

## Correction

The tool asks the site's current address, `/server/api`, and accepts every handle prefix, because the repository uses at least four. Read its robots.txt first: the library's terms ask programs to follow it. Then run one permitted live check, once the owner lifts the hold.

Built: `ncsu_repository_direct_search` and `ncsu_repository_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold, then one live check. If it is refused, stop and ask NC State University Libraries.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [Genetic Analysis of Southern Leaf Blight, Gray Leaf Spot, and Northern Leaf Blight Resistance Using Near-Isogenic Lines and Mapping Populations in Maize](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714), with the search "southern leaf blight near-isogenic lines maize"
- [Dual-Doppler Time Series of QLCS Mesovortices Observed During PERiLS.](https://repository.lib.ncsu.edu/items/79d8314a-8817-4332-9da8-5ffbf02237a7), with the search "QLCS mesovortices dual-doppler"

## Repository and search

| | |
| --- | --- |
| Official repository | [NC State Repository](https://repository.lib.ncsu.edu) ([official](https://www.lib.ncsu.edu/repository)) |
| Software | DSpace 7 or later. The exact release is not known. ([official](https://repository.lib.ncsu.edu/server/api/core/bitstreams/d01a12ea-5e59-4d84-9370-bf6999be0190/content)) |
| Search | `GET https://repository.lib.ncsu.edu/server/api/discover/search/objects?query=southern+leaf+blight+near+isogenic+lines+maize&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://repository.lib.ncsu.edu/server/api/core/items/69d2aee4-447c-4a95-bf78-afeaa2165714` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://repository.lib.ncsu.edu/items/{id}` ([official](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- "Automated tools, such as bots, crawlers, or scrapers, are expected to conform to the robots.txt and/or sitemap published on each subdomain. Automated activity that has a negative impact on site performance may be blocked or restricted." ([official](https://www.lib.ncsu.edu/terms-of-use))
- The robots file of repository.lib.ncsu.edu was not found. It must be read first, because the library's terms make it binding. ([not found](https://repository.lib.ncsu.edu/robots.txt))
- No published rate limit was found. ([not found](https://repository.lib.ncsu.edu))

## Still open

- What was the earlier denial: which address, which status and when?
- What does the site's robots.txt allow?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
