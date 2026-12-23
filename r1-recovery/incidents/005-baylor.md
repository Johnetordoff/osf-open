# 005 · Baylor University

**On hold: refused.** BEARdocs answered our one search with HTTP 403. The tool is built but switched off. It needs permission from the Texas Digital Library, which hosts the site.

## What failed

- **20 December 2026, 06:37:18 UTC: refused.** `GET https://baylor-ir.tdl.org/server/api/discover/search/objects?query=research&size=3` answered HTTP 403 after 82 ms ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). The log kept neither headers nor body, so it does not show whether the software or a firewall refused.
- The same day, the OpenAIRE index returned no records for this university ([run 50591840344](https://github.com/Johnetordoff/osf-open/actions/runs/50591840344)). That is an index, not the repository.
- **21 December, 00:22 UTC: put on hold** with eleven others ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

The address was right. DSpace lets anyone search, so a 403 after 82 ms most likely came from a filter in front of it. The Texas Digital Library, which hosts the site, says that it uses firewalls and checks for robots. We do not know whether it refused the cloud address, the client name or programs in general.

Confidence: medium. To confirm: The Texas Digital Library's answer, or the headers and body of a refusal.

## Correction

Send nothing more for now. The tool asks the documented search address, but it needs the Texas Digital Library's permission first.

Built: `baylor_beardocs_search` and `baylor_beardocs_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Texas Digital Library and Baylor Libraries for permission, then one live check.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [Examining aquatic hazards of cylindrospermopsin, a cyanobacterial toxin, in common larval fish models.](https://baylor-ir.tdl.org/items/9b0275ac-dd0c-4ae6-b1ab-dbd0b5ea6e58), with the search "cylindrospermopsin larval fish"
- [American Buddhism : a sociological perspective.](https://baylor-ir.tdl.org/items/7c22a7d2-631e-41d8-b42c-5d7e6e417104), with the search "American Buddhism sociological perspective"

## Repository and search

| | |
| --- | --- |
| Official repository | [BEARdocs](https://baylor-ir.tdl.org/) ([official](https://library.web.baylor.edu/tdlresources)) |
| Software | DSpace 9.4, hosted by the Texas Digital Library ([official](https://baylor-ir.tdl.org/server/#/server/api)) |
| Search | `GET https://baylor-ir.tdl.org/server/api/discover/search/objects?query=cylindrospermopsin+larval+fish&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://baylor-ir.tdl.org/server/api/core/items/9b0275ac-dd0c-4ae6-b1ab-dbd0b5ea6e58` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://baylor-ir.tdl.org/items/{id}` ([official](https://baylor-ir.tdl.org/items/cf9a761b-598a-449c-8e0d-a40d8733e40b)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- TDL's June 2026 session notes say it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts seen name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- No published TDL rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([not found](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- This host's robots.txt was not read. DSpace's default file asks all robots to stay off the /search pages and some listing pages. It has no rule for /server and no crawl delay. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs))
- TDL documents OAI-PMH as the way outside systems harvest these repositories and lists it as on by default. It gives lists and exact records but has no keyword search. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- Requests for access go to the TDL helpdesk, support@tdl.org, which says it answers within one business day. ([official](https://tdl.org/support/helpdesk/))

## Still open

- Will the Texas Digital Library allow a small, named, read-only client? At what rate, and from which addresses?
- Which rule produced the 403?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
