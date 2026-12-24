# 133 · University of Maryland, Baltimore County

**Search and lookup work, and a person confirmed the title.** On 24 December 2026, one run searched ScholarWorks@UMBC on the shared MD-SOAR service, found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: `mdsoar.org` answered our client with HTTP 400. John Tordoff opened it on 24 December 2026 and the title matched.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker noted that the service has an open interface, `api.mdsoar.org`, and that the UMBC part still had to be identified ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)).
- **23 December, 20:02:20 UTC: the public page refused our program.** Search and lookup worked on `api.mdsoar.org`. The record page on `mdsoar.org` answered HTTP 400 from its load balancer, `awselb/2.0`.

## Root cause

The repository was never tried before 23 December 2026. The tracker already knew the address of its interface. It still lacked the ID of the UMBC part of the shared service, and a public record to prove the match. It also had to wait for a pause that the project kept for shared DSpace sites. The ID was near at hand. It stands in the address of UMBC's own page, which the project's [directory](https://github.com/Johnetordoff/osf-open/blob/8ca9003ab22eb08f1048206d833e801af9fccdda/study-ledger/review/institutions.json#L134) has listed since 21 December, and in the service's [public settings](https://github.com/umd-lib/mdsoar-angular/blob/da2406e687828cbae342e1829274d9f5a04c8d11/config/config.yml#L88-L91).

Confidence: high. Confirmed on 23 December 2026: one search limited to UMBC found a known record.

## Correction

The tool searches the UMBC part of MD-SOAR. It asks `api.mdsoar.org` and links to `mdsoar.org`.

Built: `umbc_scholarworks_search` and `umbc_scholarworks_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The title is confirmed. The project owner decides whether that completes the check.

## Live check

- **23 December 2026, 20:02:20 UTC, no pass with an earlier version.** 4 requests, last answer HTTP 400. Not shown: title on the public page. Since then the tool has changed, also in how a lookup checks that a record belongs to UMBC. The search and the lookup send the same requests.
- **23 December 2026, 22:11:42 UTC, one request.** We asked the service's interface for its robots.txt. It leaves the address of the search open and asks for no delay. HTTP 200.
- **23 December 2026, 23:02:10 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 01:51:11 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.
- **24 December 2026, 03:51:50 UTC, no pass.** 3 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors".

Every request, with its time, address and HTTP status: [receipts/133.json](../receipts/133.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://mdsoar.org/items/7cf04977-3414-476a-a89a-8e7e44135a45) and compares its title with "Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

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

**Other sources.** DRUM is the repository of the University of Maryland, College Park, a different university. Its DOIs start with the same number as this service's, 10.13016, so a DOI alone does not show where a record belongs.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- robots.txt closes `/search`, `/browse/`, the filtered lists of communities and collections, and the account and administration pages. It leaves `/server/api` open, which the tool uses, and it asks for no delay. We read it on 23 December 2026, after the first live check. ([official](https://api.mdsoar.org/robots.txt))
- Test plan: "The backend uses the same "robots.txt" as the frontend to ensure that crawlers can access backend resources". ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace/docs/MdsoarTestPlan.md))
- No published rate limit, API terms or bot notice was found for MD-SOAR. ([where we looked](https://api.mdsoar.org/))

## Still open

- Why does the public site refuse our client with HTTP 400, while its interface answers?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
