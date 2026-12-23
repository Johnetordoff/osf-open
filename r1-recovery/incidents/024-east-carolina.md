# 024 · East Carolina University

**On hold.** The tool for The ScholarShip is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

Not established. The project notes earlier denials for this university, but keeps no address, status code or date. One possibility is an outdated address: a directory still lists `/oai/request`, while the site now uses `/server/`.

Confidence: low. To confirm: One permitted search. JSON with status 200 means nothing blocks us. A 403, 405, 429 or a check page confirms a refusal.

## Correction

The tool asks the site's current address, `/server/api`. Directories still list an older one. It needs one permitted live check, once the owner lifts the hold.

Built: `ecu_scholarship_direct_search` and `ecu_scholarship_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold, then one live check. If it is refused, stop and ask ECU's Joyner Library.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [From Warriors to Mercenaries: Tuscarora Serving as Tributaries in North Carolina 1715-1761](https://thescholarship.ecu.edu/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4), with the search "Tuscarora warriors mercenaries"
- [Postpartum Depression and Children’s Social-Emotional Development from Early Childhood Through Young Adulthood](https://thescholarship.ecu.edu/items/933d427a-bb1a-4867-9993-ac40d0fa52dc), with the search "postpartum depression social emotional development"

## Repository and search

| | |
| --- | --- |
| Official repository | [The ScholarShip](https://thescholarship.ecu.edu) ([official](https://thescholarship.ecu.edu/)) |
| Software | DSpace 7 or later. The exact release is not known. ([official](https://thescholarship.ecu.edu/server/api/core/bitstreams/ac3bc6ab-b7e8-48f3-9048-2dbc1e6c8b50/content)) |
| Search | `GET https://thescholarship.ecu.edu/server/api/discover/search/objects?query=tuscarora+warriors+mercenaries&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://thescholarship.ecu.edu/server/api/core/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://thescholarship.ecu.edu/items/{id}` ([official](https://thescholarship.ecu.edu/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- The end user agreement page holds "The ScholarShip License", a licence for depositors. We found nothing there about automated use. ([official](https://thescholarship.ecu.edu/info/end-user-agreement))
- robots file, rate limits and bot notices were not found. ([not found](https://thescholarship.ecu.edu))

## Still open

- What was the earlier denial: which address, which status and when?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
