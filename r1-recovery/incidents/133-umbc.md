# 133 · University of Maryland, Baltimore County

**Built, not checked live.** The tool for ScholarWorks@UMBC on the shared MD-SOAR service is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker noted that the service has an open interface and that the UMBC part still had to be identified ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)).

## Root cause

The repository was never tried. Two facts were missing: how to separate UMBC from the other members of the shared service, and the address of its interface. The service's public source code gives both.

Confidence: high. To confirm: One search limited to UMBC that finds a known record.

## Correction

The tool searches the UMBC part of MD-SOAR. It asks `api.mdsoar.org` and links to `mdsoar.org`.

Built: `umbc_scholarworks_search` and `umbc_scholarworks_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors](https://mdsoar.org/items/7cf04977-3414-476a-a89a-8e7e44135a45), with the search "laser fault injection"
- [Optical Flare in the gamma-ray active FSRQ PKS 2032+117](https://mdsoar.org/items/a7eb237b-d883-418e-bdd1-f3f3a7833a40), with the search "optical flare gamma-ray active FSRQ"

## Repository and search

| | |
| --- | --- |
| Official repository | [ScholarWorks@UMBC, on MD-SOAR](https://mdsoar.org/communities/b1076c89-bcbc-455c-b2df-ec2af2d813a2) ([official](https://lib.guides.umbc.edu/scholarworks)) |
| Software | DSpace 9, according to its public source code ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/pom.xml)) |
| Search | `GET https://api.mdsoar.org/server/api/discover/search/objects?query=laser+fault+injection+AND+location.comm%3A%22b1076c89-bcbc-455c-b2df-ec2af2d813a2%22&dsoType=item&page=0&size=5&scope=b1076c89-bcbc-455c-b2df-ec2af2d813a2` ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace-server-webapp/src/main/java/org/dspace/app/rest/DiscoveryRestController.java#L134)) |
| Exact record | `GET https://api.mdsoar.org/server/api/core/items/7cf04977-3414-476a-a89a-8e7e44135a45?embed=owningCollection/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity` ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace/solr/search/conf/schema.xml#L241-L281)) |
| Public page | `https://mdsoar.org/items/{id}` ([official](https://mdsoar.org/items/a7eb237b-d883-418e-bdd1-f3f3a7833a40)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Several institutions share this service. Every search is limited to this university's own part of it. A lookup succeeds only if that part owns the item.

**Other sources.** DRUM belongs to the University of Maryland, College Park, and shares a DOI prefix with this service.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- robots template disallows /search, /admin/*, /processes, /submit, /workspaceitems, /profile, /workflowitems, /browse/*, and filtered entity, collection and community pages. It does not list /server or /items. The live file was not read. ([its public source code](https://github.com/umd-lib/mdsoar-angular/blob/da2406e687828cbae342e1829274d9f5a04c8d11/src/robots.txt.ejs))
- Test plan: "The backend uses the same "robots.txt" as the frontend to ensure that crawlers can access backend resources". ([its public source code](https://github.com/umd-lib/mdsoar/blob/f2597e0c6fe57ddbd64425d0344a161af585848b/dspace/docs/MdsoarTestPlan.md))
- No published rate limit, API terms or bot notice was found for MD-SOAR. ([not found](https://api.mdsoar.org/))

## Still open

- Does the live site answer at the address that its public source code shows?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
