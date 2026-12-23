# 138 · UMass Lowell

**Built, not checked live.** The tool for Scholarship@UMass Lowell is built and passes its offline tests. The live check has not run yet. The university's current repository, RAD, offers no open search for programs, so the project owner decides whether the older one counts.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

The repository was never tried. The project knew only RAD, whose search for programs needs a sign-in, and an address for which we found no public page. The older repository's present address was missing.

Confidence: medium. To confirm: One live search on the older repository that finds a known record.

## Correction

The tool uses Scholarship@UMass Lowell, which has an open search. RAD needs a sign-in for that.

Built: `umass_lowell_scholarship_search` and `umass_lowell_scholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [An Educational Intervention to Improve Knowledge and Communication Skills for Nurses](https://uml.dspacedirect.org/items/45d05d35-db84-4ac1-a780-7e37129b9a1f), with the search "educational intervention nurses"
- [Teaching and Learning with Qualitative Research Software: Challenges for Doctoral Students and Dissertation Advisors](https://uml.dspacedirect.org/items/ab28947d-47e8-4178-ac8d-ba8cb2fd2978), with the search "qualitative research software doctoral students"

## Repository and search

| | |
| --- | --- |
| Official repository | [UMass Lowell RAD (Research, Archives and Data)](https://uml.access.preservica.com) ([official](https://www.uml.edu/myuml/submissions/2025/2025-10-27-15-27-55-introducing-umass-lowell-rad-resea.aspx)) |
| Searched instead | [Scholarship@UMass Lowell](https://uml.dspacedirect.org) |
| Software | DSpace 7 or later, hosted by LYRASIS. RAD runs on Preservica. ([official](https://uml.dspacedirect.org/items/ab28947d-47e8-4178-ac8d-ba8cb2fd2978/full)) |
| Search | `GET https://uml.dspacedirect.org/server/api/discover/search/objects?query=educational+intervention+nurses&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://uml.dspacedirect.org/server/api/core/items/45d05d35-db84-4ac1-a780-7e37129b9a1f` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://uml.dspacedirect.org/items/{uuid}` ([official](https://uml.dspacedirect.org/items/45d05d35-db84-4ac1-a780-7e37129b9a1f)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- Library guide for the older repository: it does not need a login 'to search and view collected items'. ([official](https://libguides.uml.edu/uml-ir))
- RAD search interface (Preservica Content API): 'all of these content methods require a valid access token issued through the access token API'. ([official](https://developers.preservica.com/api-reference/8-content-api))
- RAD harvesting (Preservica OAI-PMH, route /OAI-PMH): 'All requests to the Preservica OAI-PMH Data Provider require authentication', and unauthenticated access 'is no longer supported'. ([official](https://developers.preservica.com/api-reference/oai-pmh-data-provider))
- LYRASIS says its DSpace hosting includes 'Continuous performance and bot monitoring'. No published request limit was found. ([official](https://lyrasis.org/dspace-direct/))
- DSpace's standard robots file keeps crawlers off the /search web pages and does not mention /server/api. The live files of both sites were not seen. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9_x/src/robots.txt.ejs))

## Still open

- May the older repository stand for the university? The newest item that we saw is from April 2021.
- Would the library issue a read-only login for RAD?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
