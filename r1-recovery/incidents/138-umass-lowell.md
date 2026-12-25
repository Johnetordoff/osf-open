# 138 · UMass Lowell

**Built, but the old site's address no longer exists.** The tool for Scholarship@UMass Lowell passes its offline tests. On 25 December 2026 GitHub's network found no address for `uml.dspacedirect.org` in two tries, so the site has probably been closed. That is our reading; the library has not said so. The university's current repository, RAD, offers no open search for programs.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say whether that means this university, or which hold.
- **23 December, 20:59:09 and 22:03:02 UTC, and 24 December, 01:18:01 UTC: no connection.** We asked `uml.dspacedirect.org` for its robots.txt three times. No connection came about, so nothing came from the site itself. The two later receipts say why: the gateway of our test environment answered HTTP 502 in the site's place. The first gives no reason.

## Root cause

The repository was never tried before 23 December 2026. The project knew only two repository addresses: RAD, whose search for programs needs a sign-in, and `libspace.uml.edu`, for which we found no public page ([list](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/supplements.jsonl#L608)). The present address of the older repository was missing. On 25 December that address no longer existed.

Confidence: high that the address is gone, medium that the repository was closed for good. To confirm: the library says so.

## Correction

The tool uses Scholarship@UMass Lowell. Its software, DSpace, documents an open search. RAD needs a sign-in for its search.

Built: `umass_lowell_scholarship_search` and `umass_lowell_scholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask UMass Lowell Library, ask@uml.libanswers.com ([contact](https://libguides.uml.edu/uml-ir/contact)), whether the older repository is closed and whether programs may search RAD with a read-only login. Until then this tool has nothing to search.

## Live check

- **23 December 2026, 20:59:09 UTC, one request.** We asked the site for its robots.txt. No answer.
- **23 December 2026, 22:03:02 UTC, one request.** We tried once more. No answer.
- **24 December 2026, 01:18:01 UTC, one request.** We tried a third time. No answer.
- **25 December 2026.** Our test environment said this time that its own network settings block the site. So these failures say nothing about the site itself. The check can now run on GitHub, see [the README](../README.md#test).
- **25 December 2026, 12:51:52 and 12:52:29 UTC, two runs on GitHub.** Each asked for robots.txt and ended with "Name or service not known": the name `uml.dspacedirect.org` led to no address ([first](https://github.com/Johnetordoff/osf-open/actions/runs/51787929743), [second](https://github.com/Johnetordoff/osf-open/actions/runs/51788003710)). Nothing reached a site.

Every request, with its time, address and HTTP status: [receipts/138.json](../receipts/138.json). The text of the answers is not kept there. The check of the tool has not run.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [An Educational Intervention to Improve Knowledge and Communication Skills for Nurses](https://uml.dspacedirect.org/items/45d05d35-db84-4ac1-a780-7e37129b9a1f), with the search "educational intervention nurses"
- [Teaching and Learning with Qualitative Research Software: Challenges for Doctoral Students and Dissertation Advisors](https://uml.dspacedirect.org/items/ab28947d-47e8-4178-ac8d-ba8cb2fd2978), with the search "qualitative research software doctoral students"

## Repository and search

| | |
| --- | --- |
| Official repository | [UMass Lowell RAD (Research, Archives and Data)](https://uml.access.preservica.com) ([official](https://www.uml.edu/myuml/submissions/2025/2025-10-27-15-27-55-introducing-umass-lowell-rad-resea.aspx)) |
| Searched instead | [Scholarship@UMass Lowell](https://uml.dspacedirect.org) |
| Software | DSpace 7 or later, judging by [the form of its addresses](https://uml.dspacedirect.org/items/ab28947d-47e8-4178-ac8d-ba8cb2fd2978/full), hosted by LYRASIS. RAD runs on Preservica. |
| Search | `GET https://uml.dspacedirect.org/server/api/discover/search/objects?query=educational+intervention+nurses&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://uml.dspacedirect.org/server/api/core/items/45d05d35-db84-4ac1-a780-7e37129b9a1f` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://uml.dspacedirect.org/items/{uuid}` ([official](https://uml.dspacedirect.org/items/45d05d35-db84-4ac1-a780-7e37129b9a1f)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This is the university's own repository, and the tool takes every public item in it. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- One search result quoted the library's guide as saying that the older repository needs no login 'to search and view collected items'. A second search did not show that sentence, so it is not confirmed. ([where we looked](https://libguides.uml.edu/uml-ir))
- RAD search interface (Preservica Content API): 'all of these content methods require a valid access token issued through the access token API'. ([official](https://developers.preservica.com/api-reference/8-content-api))
- RAD harvesting (Preservica OAI-PMH, route /OAI-PMH): 'All requests to the Preservica OAI-PMH Data Provider require authentication', and unauthenticated access 'is no longer supported'. It still accepts a username and password, which only the library can issue. ([official](https://developers.preservica.com/api-reference/oai-pmh-data-provider))
- LYRASIS says its DSpace hosting includes 'Continuous performance and bot monitoring' and 'Proactive bot management to prevent performance issues'. No published request limit was found. ([official](https://lyrasis.org/dspace-direct/))
- DSpace's standard robots file keeps crawlers off the /search web pages and does not mention /server/api. We asked for this site's own file three times on 23 and 24 December 2026, and no connection came about. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9_x/src/robots.txt.ejs))

## Still open

- Was the older site closed, and where are its items now? Its address no longer exists. RAD has a public page for [theses and dissertations](https://uml.access.preservica.com/institutional-respository/), but it does not mention the older repository.
- May the older repository stand for the university? The newest item that we saw is from April 2021. According to search results, the [announcement of RAD](https://www.uml.edu/myuml/submissions/2025/2025-10-27-15-27-55-introducing-umass-lowell-rad-resea.aspx) in October 2025 does not say what happens to the older one. A university publishing fund named it in [2022](https://www.uml.edu/office-sustainability/curriculum-research/sustainable-publishing-fund.aspx), and a [newer page](https://www.uml.edu/office-sustainability/curriculum-research/open-access-publishing-fund.aspx) of the fund's office no longer does.
- Would the library issue a read-only login for RAD?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
