# 080 · Texas A&M University

**On hold.** The tool for OAKTrust is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.
- **Outside report: mixed.** A directory says that the site's harvesting feed answered HTTP 200 at `/server/oai/request` on 1 September 2026. For the feed's older address, `/oai/request`, it notes HTTP 403 with a Cloudflare check, without a date ([report](https://apis.io/apis/texas-a-m-university/oaktrust-oaipmh/)). It says nothing about the search that our tool uses.

## Root cause

No request to this repository is on record, so there is no failure to explain, only the group hold. The main risk is a Cloudflare check: the library's own download script of 2 October 2026 expects one on this API.

Confidence: medium. To confirm: One permitted search. JSON with status 200 clears it. A 403 or a `cf-mitigated: challenge` header confirms it.

## Correction

The tool asks DSpace's search at `/server/api`, the address that the library's own scripts use, and accepts only items whose handle, the permanent number that the repository gives each item, starts with `1969.1/`. Handles that start with `1969.3/` come from the former repository of the Galveston campus. The library's own script expects a Cloudflare check here, so the first search may be refused.

Built: `tamu_oaktrust_direct_search` and `tamu_oaktrust_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Texas A&M University Libraries, digital@library.tamu.edu, first whether a tool that shows a few results at a time fits their user agreement. Their own script expects a check for robots on this search. When they agree and the owner lifts the hold, read https://oaktrust.library.tamu.edu/robots.txt. If it leaves `/server` open, run one live check, and stop at the first refusal.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [River Flow Alterations and Environmental Flow Standards in Texas](https://oaktrust.library.tamu.edu/items/f0487703-cc6c-4e66-a7cf-b15f9d400742), with the search "river flow alterations environmental flow standards"
- [Water Availability Modeling to Support Water Management in the Lower Rio Grande Valley of Texas](https://oaktrust.library.tamu.edu/items/d26f6c1d-29aa-46cc-91c4-6e766af731a5), with the search "water availability modeling Lower Rio Grande Valley"

## Repository and search

| | |
| --- | --- |
| Official repository | [OAKTrust](https://oaktrust.library.tamu.edu) ([official](https://github.com/tamulib-dc-labs/docs/blob/51e91936a53fa8ffd90a25d1e814e5bf048fe1db/docs/source/about/05_products_and_product_ownership.rst)) |
| Software | DSpace 7 in September 2026. The exact release is not known. ([its public source code](https://github.com/tamulib-dc-labs/oaktrust_to_archipelago/blob/5afd7cd1e4d1f0dc1e3cc3001232a6ded7d6a15e/README.md)) |
| Search | `GET https://oaktrust.library.tamu.edu/server/api/discover/search/objects?query=river+flow+alterations+environmental+flow+standards+AND+handle%3A1969.1*&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://oaktrust.library.tamu.edu/server/api/core/items/f0487703-cc6c-4e66-a7cf-b15f9d400742` ([its public source code](https://github.com/tamulib-dc-labs/oaktrust_to_archipelago/blob/5afd7cd1e4d1f0dc1e3cc3001232a6ded7d6a15e/oaktrust_to_archipelago.py#L188)) |
| Public page | `https://oaktrust.library.tamu.edu/items/{id}` ([official](https://oaktrust.library.tamu.edu/items/f0487703-cc6c-4e66-a7cf-b15f9d400742)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site also holds records of the wider A&M System and its partners. A search or lookup returns only items whose handle, the permanent number that the repository gives each item, starts with `1969.1/`. That leaves out most records from the former repository of the Galveston campus (`1969.3/`). Some Galveston and partner records use `1969.1/` too and stay in. The tool says so with every search.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-tamu-oaktrust/README.md). It is not counted as a pass. Research data is in another place, [the Texas A&M collection](https://dataverse.tdl.org/dataverse/tamu) in the Texas Data Repository. The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://tamu.libguides.com/research-data-management/repositories) as its source. That service refused our request for its robots.txt on 23 December with HTTP 403 ([receipt](../receipts/093.json)), so it is no way around the hold. If the Texas Digital Library agrees, the tool for UT Health San Antonio (093) can search this collection too, with settings of its own.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- The library's own download script stops when the REST API answers "cf-mitigated: challenge". Its message: "The OakTrust REST API is not reachable from this network without a browser; try from the TAMU network/VPN or ask the OakTrust admins to allowlist your IP." For us, only asking the admins is acceptable. ([its public source code](https://github.com/tamulib-dc-labs/download-oaktrust-solr-bundles/blob/0e5db8afba3e9e53899228b1de4b7d18ae9c4824/download_oaktrust.py))
- End user agreement: users agree not to "Systematically retrieve data or other content from the Site to create or compile, directly or indirectly, a collection, compilation, database, or directory without written permission from us." It also bars any attempt to bypass access measures. The same text is in the library's DSpace 7 source. ([official](https://oaktrust.library.tamu.edu/info/end-user-agreement))
- robots template in the DSpace 7 source disallows /search, /admin/*, /processes, /submit, /workspaceitems, /profile and /workflowitems. It does not list /server or /items. The live file was not read. ([its public source code](https://github.com/TAMULib/dspace-angular/blob/b19b8b71497256d961f912fafe9e996d9c72bf93/src/robots.txt.ejs))
- No published rate limit was found. ([where we looked](https://oaktrust.library.tamu.edu))

## Still open

- Was there an earlier denial? If so, on which address, with which status, and when?
- Does the user agreement's limit on systematic retrieval matter for a tool that shows a few results at a time? Only the library can say.
- Should records of the Galveston campus and of partner organizations count for this university? Most Galveston records are left out for now, but some partner records are not.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
