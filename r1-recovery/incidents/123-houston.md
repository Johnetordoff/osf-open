# 123 · University of Houston

**On hold.** The tool for the University of Houston Institutional Repository is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

As far as the records show, this repository was never tested. The hold looks like a precaution for all the universities on Texas Digital Library servers, not an answer from this site. That is our reading. No reason is on record.

Confidence: medium. To confirm: The owner's record of what led to the hold, or one permitted search.

## Correction

The tool asks the site's own documented search. It needs one permitted live check, once the owner lifts the hold.

Built: `houston_uhir_search` and `houston_uhir_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold, then one live check. If it is refused, stop and ask the Texas Digital Library and UH Libraries.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [Aquifer Compaction at Different Depths: Observations from a Vertical GPS Array at the University of Houston Coastal Center, Texas](https://uh-ir.tdl.org/items/09c4141f-a26c-4076-81c5-51657b803fd9), with the search "aquifer compaction GPS array"
- [A history of Southern Baptists in Houston (1836-1900)](https://uh-ir.tdl.org/items/33acd6bb-8e46-4baa-b804-003fb063cf37), with the search "Southern Baptists Houston history"

## Repository and search

| | |
| --- | --- |
| Official repository | [University of Houston Institutional Repository (UHIR), part of Cougar ROAR](https://uh-ir.tdl.org/) ([official](https://guides.lib.uh.edu/roar/uhir-guidelines-and-policies)) |
| Software | DSpace 8.3 or later, hosted by the Texas Digital Library ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/4223074335/DSpace+8.2+upgrade)) |
| Search | `GET https://uh-ir.tdl.org/server/api/discover/search/objects?query=aquifer+compaction+gps+array&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://uh-ir.tdl.org/server/api/core/items/09c4141f-a26c-4076-81c5-51657b803fd9` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://uh-ir.tdl.org/items/{id}` ([official](https://uh-ir.tdl.org/items/09c4141f-a26c-4076-81c5-51657b803fd9)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- UH Libraries policy: 'By default, works deposited in UHIR are openly and freely accessible via the World Wide Web.' No rule on robots, harvesting or the API was found there. ([official](https://guides.lib.uh.edu/roar/uhir-guidelines-and-policies))
- TDL's June 2026 session notes say it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts seen name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- No published TDL rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([not found](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- This host's robots.txt was not read. DSpace's default file asks all robots to stay off the /search pages and some listing pages. It has no rule for /server and no crawl delay. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs))
- TDL documents OAI-PMH as the way outside systems harvest these repositories and lists it as on by default. It gives lists and exact records but has no keyword search. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- Requests for access go to the TDL helpdesk, support@tdl.org, which says it answers within one business day. ([official](https://tdl.org/support/helpdesk/))

## Still open

- What was behind the hold of 21 December?
- Does the Texas Digital Library's filter against robots cover this site?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
