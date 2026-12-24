# 055 · NC State University

**On hold.** The tool for the NC State Repository is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.

## Root cause

Not established. The project keeps no address, status code or date for this university, only the group hold. The library's terms say that automated activity which slows the site may be blocked. An earlier block is possible but not shown.

Confidence: low. To confirm: One permitted search. JSON with status 200 means nothing blocks us. A 403, 405, 429 or a check page confirms a refusal.

## Correction

The tool asks DSpace's search at `/server/api`. It accepts an item with any handle, the permanent number that the repository gives each item, because the handles here have at least four different beginnings. The library's terms ask programs to follow the site's robots.txt. So once the owner lifts the hold, read that file first, then run one live check.

Built: `ncsu_repository_direct_search` and `ncsu_repository_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold. Then read https://repository.lib.ncsu.edu/robots.txt, and if it leaves `/server` open, run one live check. If either says no, stop and ask NC State University Libraries, repository@ncsu.edu.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Genetic Analysis of Southern Leaf Blight, Gray Leaf Spot, and Northern Leaf Blight Resistance Using Near-Isogenic Lines and Mapping Populations in Maize](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714), with the search "southern leaf blight near-isogenic lines maize"
- [Dual-Doppler Time Series of QLCS Mesovortices Observed During PERiLS.](https://repository.lib.ncsu.edu/items/79d8314a-8817-4332-9da8-5ffbf02237a7), with the search "QLCS mesovortices dual-doppler"

## Repository and search

| | |
| --- | --- |
| Official repository | [NC State Repository](https://repository.lib.ncsu.edu) ([official](https://www.lib.ncsu.edu/repository)) |
| Software | DSpace 7 or later, judging by [the form of its file addresses](https://repository.lib.ncsu.edu/server/api/core/bitstreams/d01a12ea-5e59-4d84-9370-bf6999be0190/content). The exact release is not known. |
| Search | `GET https://repository.lib.ncsu.edu/server/api/discover/search/objects?query=southern+leaf+blight+near+isogenic+lines+maize&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://repository.lib.ncsu.edu/server/api/core/items/69d2aee4-447c-4a95-bf78-afeaa2165714` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://repository.lib.ncsu.edu/items/{id}` ([official](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site belongs to the university, but it also holds the proceedings of the Winter Simulation Conference, whose authors can be from anywhere. The tool says so with every search. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-ncsu-repository/README.md). It is not counted as a pass. The university's researchers can publish their data at [Dryad](https://datadryad.org/). The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://www.lib.ncsu.edu/data-management/dryad) as its source. Dryad refused the first search of our earlier tool for UC Berkeley on 23 December with HTTP 403 ([receipt](../receipts/101.json)), so we have not asked it about this university. If Dryad agrees, the code of that tool, which is still here, can search this university's data too, with settings of its own.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- "Automated tools, such as bots, crawlers, or scrapers, are expected to conform to the robots.txt and/or sitemap published on each subdomain. Automated activity that has a negative impact on site performance may be blocked or restricted." ([official](https://www.lib.ncsu.edu/terms-of-use))
- Annual report 2025-26: "Worked to ensure the reliability of the Libraries' mission-critical website in the face of heightened traffic and threats from Internet crawlers and bots." It speaks of the main website, not the repository. ([official](https://www.lib.ncsu.edu/sites/default/files/pdf/2026-08/Libraries-Annual-Report-2025-26.pdf))
- We have not read the site's robots.txt, because we sent no request. It must be read first, because the library's terms make it binding. No published rate limit was found. ([where we looked](https://repository.lib.ncsu.edu))

## Still open

- Was there an earlier denial? If so, on which address, with which status, and when?
- What does the site's robots.txt allow?
- Should the conference papers be left out? That needs the ID of their collection, which one permitted request would show.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
