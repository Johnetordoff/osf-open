# 051 · Montana State University

**On hold: no answer.** The tool for ScholarWorks is built and passes its offline tests. On 25 December 2026 the connection was closed without an answer to our first request, for the site's robots.txt. We sent nothing more, and the tool is switched off until the library agrees.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.
- **25 December, 14:44:10 UTC: no answer.** The project owner had allowed one live check. Our first request was for `https://scholarworks.montana.edu/robots.txt`. The connection opened, but it was closed within about a second, without a status code or any text ([receipt](../receipts/051.json)).

## Root cause

Not established. Three causes fit: a filter in front of the site, a short fault of the site, or a fault of the network that our requests pass through. The last one is less likely, because the log of that network shows no failure for this site, and NC State's site, which was added to our network list together with this one, answered five seconds later. A filter may go by the name of our program or by the network that our test ran on. It would also fit the project's hold of 21 December. We found no public notice of a filter or a fault, and the library says that the repository is open to search engines.

Confidence: low. To confirm: A person opens https://scholarworks.montana.edu/robots.txt in a browser. If it does not open there either, the site probably has a lasting fault, or its filter covers that person's network too. A second try from another network helps to tell. If it does open, that settles nothing, because a filter and a short fault that is over look the same, there or in our own network. The university's [status page](https://www.montana.edu/uit/services-status/), which we have not read, may show a fault. Only the library can say for certain.

## Correction

The tool asks DSpace's search at `/server/api`. The site shows that address, but we have not seen the search answer. It leaves out the work of Montana State University Billings, a separate university on the same site. Nothing in the tool is known to be wrong. It needs the library's permission, then one live check.

Built: `montana_state_scholarworks_direct_search` and `montana_state_scholarworks_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Montana State University Library ([Ask the Library](https://ask.lib.montana.edu)) whether a small read-only tool may use the search, and whether its site closed the connection to us. For its logs: the request went out on 25 December 2026 at 14:44:10 UTC (7:44 a.m. in Bozeman) under the name `research-metadata-check/1.0`. When it agrees and the project owner lifts the hold, read https://scholarworks.montana.edu/robots.txt, and if it leaves `/server` open, run one live check.

## Live check

- **25 December 2026, 14:44:10 UTC, one request.** We asked the site for its robots.txt. The connection was closed without an answer.

Every request, with its time, address and HTTP status: [receipts/051.json](../receipts/051.json). The check of the tool has not run.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Viewfinder Case Study: Evaluating AI features in licensed library resources](https://scholarworks.montana.edu/items/8a33aa80-f149-4c45-b1f5-6a596180cbfc), with the search "Viewfinder AI library"
- [Counterfactual Explanations of Neural Network-Generated Response Curves](https://scholarworks.montana.edu/items/7ec4e6a4-ffa5-4405-9cc7-66048b8919ad), with the search "counterfactual explanations neural network"

## Repository and search

| | |
| --- | --- |
| Official repository | [ScholarWorks](https://scholarworks.montana.edu) ([official](https://scholarworks.montana.edu/home)) |
| Software | DSpace 7 or later, judging by [the form of its file addresses](https://scholarworks.montana.edu/server/api/core/bitstreams/90ba98ec-406f-4ea0-8007-767768d67c68/content). The exact release is not known. |
| Search | `GET https://scholarworks.montana.edu/server/api/discover/search/objects?query=viewfinder+ai+library+AND+NOT+location.comm%3A%22610c29f4-db2a-4271-823e-579af0f45922%22&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://scholarworks.montana.edu/server/api/core/items/8a33aa80-f149-4c45-b1f5-6a596180cbfc?embed=owningCollection/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://scholarworks.montana.edu/items/{id}` ([official](https://scholarworks.montana.edu/items/8a33aa80-f149-4c45-b1f5-6a596180cbfc)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site also holds the work of Montana State University Billings, a separate university. Every search leaves that part out, and a lookup succeeds only if the item is public and lies outside it.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-montana-state-scholarworks/README.md). It is not counted as a pass. The university's researchers can publish their data at [Dryad](https://datadryad.org/). The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://lib.montana.edu/services/data/repositories) as its source. Dryad refused the first search of our earlier tool for UC Berkeley on 23 December with HTTP 403 ([receipt](../receipts/101.json)), so we have not asked it about this university. The likely cause was the address of our test environment: on 25 December the project's [Finder for UC Berkeley Research Data](../../plugins/finder-for-uc-berkeley-research-data/README.md), which searches Dryad, passed its live check on GitHub ([run](https://github.com/Johnetordoff/osf-open/actions/runs/51696985149)). A Finder like it could cover this university's data too. It would be another source than the listed repository, so the project owner decides.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only the public interfaces of DataCite and OpenAlex.

- "ScholarWorks is a tool that is open to the public and as such is accessible by search engines and through its own interface to as wide an audience as possible." ([official](https://www.lib.montana.edu/services/publication/swpolicies.html))
- We could not read the site's robots.txt, because the connection was closed without an answer. The text of the end user agreement, rate limits and bot notices were not found. ([where we looked](https://scholarworks.montana.edu))

## Still open

- Does the site's robots.txt open in a browser, and does it leave `/server` open?
- Was there an earlier denial? If so, on which address, with which status, and when?
- Do Montana State University-Northern or Great Falls College have a part of this site too?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
