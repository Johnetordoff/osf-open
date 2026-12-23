# 133 · University of Maryland, Baltimore County

**Search and lookup work, not yet a pass.** On 23 December 2026, one run searched ScholarWorks@UMBC on the shared MD-SOAR service, found a known record, read the same record by its ID and moved on by one page. The title on the public page is not confirmed: `mdsoar.org` answered our client with HTTP 400, so a person has to open it.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker noted that the service has an open interface, `api.mdsoar.org`, and that the UMBC part still had to be identified ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)).
- **23 December, 20:02:20 UTC: the public page refused our program.** Search and lookup worked on `api.mdsoar.org`. The record page on `mdsoar.org` answered HTTP 400 from its load balancer, `awselb/2.0`.

## Root cause

The repository was never tried before 23 December 2026. The tracker already knew the address of its interface. It still lacked the ID of the UMBC part of the shared service, and a public record to prove the match. It also had to wait for a pause that the project kept for shared DSpace sites. The service's public source code gives the ID.

Confidence: high. To confirm: One search limited to UMBC that finds a known record. This worked on 23 December.

## Correction

The tool searches the UMBC part of MD-SOAR. It asks `api.mdsoar.org` and links to `mdsoar.org`.

Built: `umbc_scholarworks_search` and `umbc_scholarworks_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** A person opens the public page once and compares the title. The project owner decides whether that completes the check.

## Live check

- **23 December 2026, 20:02:20 UTC, no pass.** 4 requests, last answer HTTP 400. Not shown: title on the public page.

Every request and answer: [receipts/133.json](../receipts/133.json).

To finish it, a person opens [the public page](https://mdsoar.org/items/7cf04977-3414-476a-a89a-8e7e44135a45) and compares its title with "Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors](https://mdsoar.org/items/7cf04977-3414-476a-a89a-8e7e44135a45), with the search "laser fault injection"
- [Optical Flare in the gamma-ray active FSRQ PKS 2032+117](https://mdsoar.org/items/a7eb237b-d883-418e-bdd1-f3f3a7833a40), with the search "optical flare gamma-ray active FSRQ"

## Repository and search

| | |
| --- | --- |
| Official repository | [ScholarWorks@UMBC, on MD-SOAR](https://mdsoar.org/communities/b1076c89-bcbc-455c-b2df-ec2af2d813a2) ([official](https://lib.guides.umbc.edu/scholarworks)) |
| Software | DSpace 9, according to its public source code ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/pom.xml)) |
| Search | `GET https://api.mdsoar.org/server/api/discover/search/objects?query=laser+fault+injection+AND+location.comm%3A%22b1076c89-bcbc-455c-b2df-ec2af2d813a2%22&dsoType=item&page=0&size=5&scope=b1076c89-bcbc-455c-b2df-ec2af2d813a2` ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace-server-webapp/src/main/java/org/dspace/app/rest/DiscoveryRestController.java#L134)) |
| Exact record | `GET https://api.mdsoar.org/server/api/core/items/7cf04977-3414-476a-a89a-8e7e44135a45?embed=owningCollection/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity` ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace-server-webapp/src/main/java/org/dspace/app/rest/RestResourceController.java#L203)) |
| Public page | `https://mdsoar.org/items/{id}` ([official](https://mdsoar.org/items/a7eb237b-d883-418e-bdd1-f3f3a7833a40)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Several institutions share this service. Every search is limited to this university's own part of it. A lookup succeeds only if that part owns the item. The search can also show items that another member only shares with it. The lookup decides.

**Other sources.** DRUM belongs to the University of Maryland, College Park, and shares a DOI prefix with this service.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- robots template disallows /search, /admin/*, /processes, /submit, /workspaceitems, /profile, /workflowitems, /browse/*, and filtered entity, collection and community pages. It does not list /server or /items. The live file was not read. ([its public source code](https://github.com/umd-lib/mdsoar-angular/blob/da2406e687828cbae342e1829274d9f5a04c8d11/src/robots.txt.ejs))
- Test plan: "The backend uses the same "robots.txt" as the frontend to ensure that crawlers can access backend resources". ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace/docs/MdsoarTestPlan.md))
- No published rate limit, API terms or bot notice was found for MD-SOAR. ([where we looked](https://api.mdsoar.org/))

## Still open

- Why does the public site refuse our client with HTTP 400, while its interface answers?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
