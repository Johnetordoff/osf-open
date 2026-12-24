# 005 · Baylor University

**On hold: refused.** BEARdocs answered our one search with HTTP 403. The tool is built but switched off. It needs permission from the Texas Digital Library, which hosts the site.

## What failed

- **20 December 2026, 06:34:57 UTC: nothing in an index.** OpenAIRE, an outside index of repositories, returned no records for this one ([run 50591840344](https://github.com/Johnetordoff/osf-open/actions/runs/50591840344)). That says nothing about the repository itself.
- **20 December 2026, 06:37:18 UTC: refused.** `GET https://baylor-ir.tdl.org/server/api/discover/search/objects?query=research&size=3` answered HTTP 403 after 82 ms ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). The log kept neither headers nor body, so it does not show whether the software or a firewall refused. The log does not print the address. [The script](https://github.com/Johnetordoff/osf-open/blob/59a4844489bc993d5b90f199d60f4c5c838ae639/institutional-finders/r1_openaire_probe.py) builds it. It ran on a GitHub cloud machine and named itself `IndependentResearchFinderQA/0.1`.
- **21 December, 00:22 UTC: put on hold** with eleven others ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **21 December, by 14:45 UTC: another Baylor source, no result.** One request for a dataset of Baylor's Mayborn Museum in GBIF, an outside index, answered HTTP 200, but the project's check could not read it ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7916084052)). That is not BEARdocs.

## Root cause

Most likely a filter in front of the site. DSpace lets anyone search by default, and the refusal came after only 82 ms. The Texas Digital Library, which hosts the site, says that it uses firewalls and checks for robots, but not on which sites. The log kept neither headers nor body, so this is an inference. We do not know whether the cloud address, the client name or programs in general were refused. On 23 December the Texas Data Repository, on the same service, refused our present client too (HTTP 403 from CloudFront, [receipt](../receipts/093.json)). That makes a filter more likely.

Confidence: medium. To confirm: The Texas Digital Library's answer, or the headers and body of a refusal.

## Correction

Send nothing more for now, and do not change the client to get through. The refused request named itself `IndependentResearchFinderQA/0.1`. Our tools now use `research-metadata-check/1.0`, so ask for permission under that name. The tool asks DSpace's usual search address, but it needs the Texas Digital Library's permission first.

Built: `baylor_beardocs_search` and `baylor_beardocs_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Texas Digital Library, support@tdl.org, and Baylor Libraries, libraryquestions@baylor.edu, for permission. When they agree and the owner lifts the hold, read https://baylor-ir.tdl.org/robots.txt, then run one live check.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [The Boudouard reaction for thermal energy storage and transport.](https://baylor-ir.tdl.org/items/cf9a761b-598a-449c-8e0d-a40d8733e40b), with the search "Boudouard reaction thermal energy storage"
- [American Buddhism : a sociological perspective.](https://baylor-ir.tdl.org/items/7c22a7d2-631e-41d8-b42c-5d7e6e417104), with the search "American Buddhism sociological perspective"

## Repository and search

| | |
| --- | --- |
| Official repository | [BEARdocs](https://baylor-ir.tdl.org/) ([official](https://library.web.baylor.edu/tdlresources)) |
| Software | DSpace, hosted by the Texas Digital Library (TDL). A search result of about October 2026 shows version 9.4-SNAPSHOT. ([official](https://baylor-ir.tdl.org/server/#/server/api)) |
| Search | `GET https://baylor-ir.tdl.org/server/api/discover/search/objects?query=boudouard+reaction+thermal+energy+storage&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://baylor-ir.tdl.org/server/api/core/items/cf9a761b-598a-449c-8e0d-a40d8733e40b` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://baylor-ir.tdl.org/items/{id}` ([official](https://baylor-ir.tdl.org/items/cf9a761b-598a-449c-8e0d-a40d8733e40b)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This is the university's own repository, and the tool takes every public item in it. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** Research data is in another place, [BEARdata](https://dataverse.tdl.org/dataverse/baylor) in the Texas Data Repository. The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://library.web.baylor.edu/dds/services-research) as its source. That service refused our request for its robots.txt on 23 December with HTTP 403 ([receipt](../receipts/093.json)), so it is no way around the hold. If the Texas Digital Library agrees, the tool for UT Health San Antonio (093) can search this collection too, with settings of its own.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- TDL's notes from a session in June 2026 say that it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts we saw name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- For the DSpace sites that TDL hosts, no published rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([where we looked](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- This host's robots.txt was not read. DSpace's default file asks all robots to stay off the /search pages and some listing pages. It has no rule for /server and no crawl delay. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs))
- TDL documents OAI-PMH as the way outside systems harvest these repositories and lists it as on by default. It gives lists and exact records but has no keyword search. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- Requests for access go to TDL's help desk, support@tdl.org. The office is closed from 23 December 2026 to 1 January 2027, and the help desk is back on 4 January. ([official](https://tdl.org/))

## Still open

- Will the Texas Digital Library allow a small read-only client named `research-metadata-check/1.0`? At what rate, and from which addresses?
- Which rule produced the 403?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
