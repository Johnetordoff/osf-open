# 051 · Montana State University

**On hold.** The tool for ScholarWorks is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

Not established. The project keeps no address, status code or date for this university, only the group hold. We found no public notice of a check for robots, and the library says that the repository is open to search engines.

Confidence: low. To confirm: One permitted search. JSON with status 200 means nothing blocks us. A 403, 405, 429 or a check page confirms a refusal.

## Correction

The tool asks the site's current address, `/server/api`. It needs one permitted live check, once the owner lifts the hold.

Built: `montana_state_scholarworks_direct_search` and `montana_state_scholarworks_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold, then one live check. If it is refused, stop and ask Montana State University Library.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [Counterfactual Explanations of Neural Network-Generated Response Curves](https://scholarworks.montana.edu/items/7ec4e6a4-ffa5-4405-9cc7-66048b8919ad), with the search "counterfactual explanations neural network"
- [Viewfinder Case Study: Evaluating AI features in licensed library resources](https://scholarworks.montana.edu/items/8a33aa80-f149-4c45-b1f5-6a596180cbfc), with the search "evaluating AI features library resources"

## Repository and search

| | |
| --- | --- |
| Official repository | [ScholarWorks](https://scholarworks.montana.edu) ([official](https://scholarworks.montana.edu/home)) |
| Software | DSpace 7 or later. The exact release is not known. ([official](https://scholarworks.montana.edu/server/api/core/bitstreams/90ba98ec-406f-4ea0-8007-767768d67c68/content)) |
| Search | `GET https://scholarworks.montana.edu/server/api/discover/search/objects?query=counterfactual+explanations+neural+network&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://scholarworks.montana.edu/server/api/core/items/7ec4e6a4-ffa5-4405-9cc7-66048b8919ad` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://scholarworks.montana.edu/items/{id}` ([official](https://scholarworks.montana.edu/items/8a33aa80-f149-4c45-b1f5-6a596180cbfc)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- "ScholarWorks is a tool that is open to the public and as such is accessible by search engines and through its own interface to as wide an audience as possible." ([official](https://www.lib.montana.edu/services/publication/swpolicies.html))
- robots file, end user agreement text, rate limits and bot notices were not found. ([not found](https://scholarworks.montana.edu))

## Still open

- What was the earlier denial: which address, which status and when?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
