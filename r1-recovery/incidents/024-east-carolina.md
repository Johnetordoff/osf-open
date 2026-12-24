# 024 · East Carolina University

**On hold.** The tool for The ScholarShip is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.
- **23 December: a project note speaks of "earlier provider denials"** for this university ([note](https://github.com/Johnetordoff/osf-open/blob/75101a2be8d9200f2604b93572326319c60b819d/institutional-finders/unqualified.json)). We found no record of one.

## Root cause

Not established. The tracker records no request and no refusal for this university, only the group hold. A project note of 23 December speaks of "earlier provider denials", but gives no address, status code or date.

Confidence: low. To confirm: One permitted search. JSON with status 200 means nothing blocks us. A 403, 405, 429 or a check page confirms a refusal.

## Correction

The tool asks DSpace's search at `/server/api`. The site shows that address, but we have not seen the search answer. It needs one permitted live check, once the owner lifts the hold.

Built: `ecu_scholarship_direct_search` and `ecu_scholarship_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask ECU's Joyner Library, scholarlycomm@ecu.edu, first, because a project note mentions earlier refusals. When it agrees and the owner lifts the hold, read https://thescholarship.ecu.edu/robots.txt. If it leaves `/server` open, run one live check, and stop at the first refusal.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [From Warriors to Mercenaries: Tuscarora Serving as Tributaries in North Carolina 1715-1761](https://thescholarship.ecu.edu/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4), with the search "Tuscarora warriors mercenaries"
- [Postpartum Depression and Children’s Social-Emotional Development from Early Childhood Through Young Adulthood](https://thescholarship.ecu.edu/items/933d427a-bb1a-4867-9993-ac40d0fa52dc), with the search "postpartum depression social emotional development"

## Repository and search

| | |
| --- | --- |
| Official repository | [The ScholarShip](https://thescholarship.ecu.edu) ([official](https://thescholarship.ecu.edu/)) |
| Software | DSpace 7 or later, judging by [the form of its file addresses](https://thescholarship.ecu.edu/server/api/core/bitstreams/ac3bc6ab-b7e8-48f3-9048-2dbc1e6c8b50/content). The exact release is not known. |
| Search | `GET https://thescholarship.ecu.edu/server/api/discover/search/objects?query=tuscarora+warriors+mercenaries+AND+handle%3A10342*&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://thescholarship.ecu.edu/server/api/core/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://thescholarship.ecu.edu/items/{id}` ([official](https://thescholarship.ecu.edu/items/abdef0d0-f3ff-42d8-a30f-eac1632ba4f4)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This is the university's own repository. A search or lookup returns only items whose handle, the permanent number that the repository gives each item, starts with `10342/`, and a lookup succeeds only if the item is public. The site also holds public test records, such as "Test title" (10342/15006), and a "Test Community". They use `10342/` too, so the tool does not leave them out yet. To leave out the community, it needs the community's ID from the site. We do not know whether "Test title" is in it.

**Other sources.** The library also offers the same records as a harvesting feed, at `/server/oai/`. The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-ecu-scholarship/README.md). It is not counted as a pass.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- The About page says The ScholarShip "supports the Open Archives Initiative's Protocol for Metadata Harvesting (OAI-PMH) v2.0 as a data provider", base URL https://thescholarship.ecu.edu/server/oai/. So metadata harvesting is offered; nothing is said about the REST API. ([official](https://thescholarship.ecu.edu/static/about))
- The end user agreement page holds "The ScholarShip License", a license for depositors. We found nothing there about automated use. ([official](https://thescholarship.ecu.edu/info/end-user-agreement))
- We have not read the site's robots.txt, because we sent no request. Rate limits and bot notices were not found. ([where we looked](https://thescholarship.ecu.edu))

## Still open

- Was there an earlier denial? If so, on which address, with which status, and when?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
