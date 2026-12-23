# 089 · UT Dallas

**Built, not checked live.** The tool for Treasures @ UT Dallas is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

The repository was never tried. The tracker asked for an official, permitted search first, and nobody had recorded one. DSpace documents its search for all current versions.

Confidence: high. To confirm: One live search and one lookup.

## Correction

The tool asks the site's current address, `/server/api`.

Built: `utdallas_treasures_search` and `utdallas_treasures_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [Wind Farm Modeling: From the Meso-Scale to the Micro-Scale](https://utd-ir.tdl.org/items/0504f2ec-d7b0-4022-a94c-25071ead5c96), with the search "wind farm modeling scale"
- [Modeling Trace Gas Sensors with the Coupled Pressure-Temperature Equations](https://utd-ir.tdl.org/items/ff283e8e-c0cb-426e-93f7-d72d60a7e27b), with the search "trace gas sensors modeling"

## Repository and search

| | |
| --- | --- |
| Official repository | [Treasures @ UT Dallas](https://utd-ir.tdl.org/) ([official](https://library.utdallas.edu/special-collections-archives/university-archives/)) |
| Software | DSpace 8.3 or later, hosted by the Texas Digital Library ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/4223074335/DSpace+8.2+upgrade)) |
| Search | `GET https://utd-ir.tdl.org/server/api/discover/search/objects?query=wind+farm+modeling+scale&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://utd-ir.tdl.org/server/api/core/items/0504f2ec-d7b0-4022-a94c-25071ead5c96` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://utd-ir.tdl.org/items/{id}` ([official](https://utd-ir.tdl.org/items/0504f2ec-d7b0-4022-a94c-25071ead5c96)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- The home page presents Treasures as a place to showcase, organize, share and preserve research and scholarship in an open access repository. Copyright in theses stays with the authors. ([official](https://utd-ir.tdl.org/))
- TDL's June 2026 session notes say it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts seen name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- No published TDL rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([not found](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- This host's robots.txt was not read. DSpace's default file asks all robots to stay off the /search pages and some listing pages. It has no rule for /server and no crawl delay. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs))
- TDL documents OAI-PMH as the way outside systems harvest these repositories and lists it as on by default. It gives lists and exact records but has no keyword search. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- Requests for access go to the TDL helpdesk, support@tdl.org, which says it answers within one business day. ([official](https://tdl.org/support/helpdesk/))

## Still open

- The Texas Digital Library refused our request to Baylor's repository. Does the same filter cover this site?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
