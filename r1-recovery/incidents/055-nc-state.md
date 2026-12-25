# 055 · NC State University

**On hold: a web page instead of data.** The tool for the NC State Repository is built and passes its offline tests. On 25 December 2026 the site's robots.txt left open the address that our tool uses, but our first search there got a web page instead of data, and we stopped. The tool is switched off until the library agrees.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.
- **25 December, 14:45:03 UTC: no data.** The project owner had allowed one live check. The first search answered HTTP 200, but with a web page (`text/html`) instead of data, so we stopped ([receipt](../receipts/055.json)).

## Root cause

Not established. At UMBC (133), which also runs DSpace, the same kind of search returns data. So the form of our request is probably not the cause. Three causes fit:

- A check for robots. Those that we met at other sites came with HTTP 202 or 403, but some filters use 200 ([for example Anubis](https://github.com/TecharoHQ/anubis/blob/v1.23.1/data/botPolicies.yaml#L210-L212)). The library's terms say that automated activity which slows the site may be blocked. We found no public notice of a check for robots.
- An error or maintenance page.
- A web server that passes this address to DSpace's website program instead of its search interface. The robots.txt that we got comes from that program. Its releases 7.6.3 and 8.1 answer an address that they do not know with their start page and HTTP 200 ([code of 8.1](https://github.com/DSpace/dspace-angular/blob/dspace-8.1/server.ts#L223-L232)). Other releases answer HTTP 404, unless building pages on the server is switched off or fails. This cause is less likely, because the site's file addresses begin with `/server/api` too.

Our receipt keeps the type of an answer and not its text, so we cannot tell which it was.

Confidence: low. To confirm: A person opens [the same search](https://repository.lib.ncsu.edu/server/api/discover/search/objects?query=qlcs&dsoType=item&page=0&size=10) in a browser. Data, with many curly brackets, means that the search works for people. Then either the site treats our program differently, or we met a short fault. If the repository's own website appears, for example with "page not found", the search is not open at this address. Any other page says in its own words what stopped us. Only the library can say for certain.

## Correction

The tool asks DSpace's search at `/server/api`. It accepts an item with any handle, the permanent number that the repository gives each item, because the handles here have at least four different beginnings. The library's terms ask programs to follow the site's robots.txt, and that file leaves the tool's addresses open. Nothing in the tool is known to be wrong. If the web page was a check for robots, the tool must not try to pass it, and only the library can let it in.

Built: `ncsu_repository_direct_search` and `ncsu_repository_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask NC State University Libraries, repository@ncsu.edu, whether a small read-only tool may use the search, and what answered it with a web page. For their logs: the search went out on 25 December 2026 at 14:45:03 UTC (9:45 a.m. in Raleigh) under the name `research-metadata-check/1.0`. When they agree and the project owner lifts the hold, run one live check.

## Live check

- **25 December 2026, 14:44:15 UTC, one request.** We asked the site for its robots.txt. It leaves the tool's addresses open to programs in general and asks for no delay. HTTP 200.
- **25 December 2026, 14:45:03 UTC, no pass.** 1 request, last answer HTTP 200 with a web page instead of data. Not shown: known record found by search, same record by lookup, second page, title on the public page.

Every request, with its time, address and HTTP status: [receipts/055.json](../receipts/055.json). The text of the answers is not kept there.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Dual-Doppler Time Series of QLCS Mesovortices Observed During PERiLS.](https://repository.lib.ncsu.edu/items/79d8314a-8817-4332-9da8-5ffbf02237a7), with the search "QLCS"
- [Genetic Analysis of Southern Leaf Blight, Gray Leaf Spot, and Northern Leaf Blight Resistance Using Near-Isogenic Lines and Mapping Populations in Maize](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714), with the search "southern leaf blight near-isogenic lines maize"

## Repository and search

| | |
| --- | --- |
| Official repository | [NC State Repository](https://repository.lib.ncsu.edu) ([official](https://www.lib.ncsu.edu/repository)) |
| Software | DSpace, probably 7.6.2 to 7.6.7, 8.0 to 8.3 or 9.0 to 9.2. The site's robots.txt equals [the template of these releases](https://github.com/DSpace/dspace-angular/blob/dspace-7.6.2/src/robots.txt.ejs). From 8.4, 9.3 and 10.0 on, the template has [two more rules](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs). [The site's file addresses](https://repository.lib.ncsu.edu/server/api/core/bitstreams/d01a12ea-5e59-4d84-9370-bf6999be0190/content) have the form of DSpace 7 or later too. The exact release is not known. |
| Search | `GET https://repository.lib.ncsu.edu/server/api/discover/search/objects?query=qlcs&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://repository.lib.ncsu.edu/server/api/core/items/79d8314a-8817-4332-9da8-5ffbf02237a7` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://repository.lib.ncsu.edu/items/{id}` ([official](https://repository.lib.ncsu.edu/items/69d2aee4-447c-4a95-bf78-afeaa2165714)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site belongs to the university, but it also holds the proceedings of the Winter Simulation Conference, whose authors can be from anywhere. The tool says so with every search. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-ncsu-repository/README.md). It is not counted as a pass. The university's researchers can publish their data at [Dryad](https://datadryad.org/). The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://www.lib.ncsu.edu/data-management/dryad) as its source. Dryad refused the first search of our earlier tool for UC Berkeley on 23 December with HTTP 403 ([receipt](../receipts/101.json)), so we have not asked it about this university. The likely cause was the address of our test environment: on 25 December the project's [Finder for UC Berkeley Research Data](../../plugins/finder-for-uc-berkeley-research-data/README.md), which searches Dryad, passed its live check on GitHub ([run](https://github.com/Johnetordoff/osf-open/actions/runs/51696985149)). A Finder like it could cover this university's data too. It would be another source than the listed repository, so the project owner decides.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- "Automated tools, such as bots, crawlers, or scrapers, are expected to conform to the robots.txt and/or sitemap published on each subdomain. Automated activity that has a negative impact on site performance may be blocked or restricted." ([official](https://www.lib.ncsu.edu/terms-of-use))
- Annual report 2025-26: "Worked to ensure the reliability of the Libraries' mission-critical website in the face of heightened traffic and threats from Internet crawlers and bots." It speaks of the main website, not the repository. ([official](https://www.lib.ncsu.edu/sites/default/files/pdf/2026-08/Libraries-Annual-Report-2025-26.pdf))
- robots.txt closes `/search`, the pages for administration and submission, and filtered lists on entity pages. It leaves `/server/api` and `/items/` open, which the tool uses, and it asks for no delay. We read it on 25 December 2026, before the first search. ([official](https://repository.lib.ncsu.edu/robots.txt))
- The file gives the site map as `http://localhost:4000/sitemap_index.xml`, an internal address that nobody outside can open. That is worth telling the library, because its terms point programs to the site map too.
- No published rate limit was found. ([where we looked](https://repository.lib.ncsu.edu))

## Still open

- What was the web page that came instead of data?
- Was there an earlier denial? If so, on which address, with which status, and when?
- Should the conference papers be left out? That needs the ID of their collection, which one permitted request would show.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
