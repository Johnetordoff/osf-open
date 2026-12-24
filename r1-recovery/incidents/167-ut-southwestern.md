# 167 · UT Southwestern

**On hold.** The tool for the UT Southwestern Institutional Repository is built and passes its offline tests. It is switched off until the Texas Digital Library agrees and the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.

## Root cause

As far as the records show, this repository was never tested. The hold covers twelve universities together and gives no reason for this one. The tracker calls them its "Former 12 priority", so the project had meant to try them first. It allows no live attempts "while denied/challenged or throttled", so some of them may have refused or slowed requests before. Of the nine on our list, only Baylor's refusal is on record. The Texas Digital Library, which hosts this site, also runs Baylor's repository and the Texas Data Repository. Both refused us, on 20 and 23 December. So a refusal here is possible.

Confidence: medium. To confirm: The owner's record of what led to the hold, or one permitted search.

## Correction

The tool uses the search that DSpace, the site's software, documents. We have not seen it answer here. The Texas Digital Library has to agree first. After that it needs one live check, once the owner lifts the hold.

Built: `utsouthwestern_repository_search` and `utsouthwestern_repository_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Texas Digital Library, support@tdl.org, and UT Southwestern Library, LibWebmaster@utsouthwestern.edu, for permission. Two other sites on this service have refused us: Baylor's on 20 December and the Texas Data Repository on 23 December. When they agree and the owner lifts the hold, read https://utswmed-ir.tdl.org/robots.txt, then run one live check.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Transcriptional Regulation of Neural Crest-Derived Pharyngeal Arch Artery Development](https://utswmed-ir.tdl.org/items/460e28c0-7c4c-4d96-9512-ef0ec7c40018), with the search "neural crest pharyngeal arch artery"
- [ERK1/2 Activation in Macrophages Is Necessary for Efficient Leishmania amazonensis Internalization and Pathogenesis](https://utswmed-ir.tdl.org/items/e54e079b-c596-4535-85d6-e769417c715e), with the search "Leishmania amazonensis macrophages internalization"

## Repository and search

| | |
| --- | --- |
| Official repository | [UT Southwestern Institutional Repository](https://utswmed-ir.tdl.org/) ([official](https://library.utsouthwestern.edu/main/instrepostform.aspx)) |
| Software | DSpace 8.3 or later, hosted by the Texas Digital Library (TDL) ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content)) |
| Search | `GET https://utswmed-ir.tdl.org/server/api/discover/search/objects?query=neural+crest+pharyngeal+arch+artery&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://utswmed-ir.tdl.org/server/api/core/items/460e28c0-7c4c-4d96-9512-ef0ec7c40018` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://utswmed-ir.tdl.org/items/{id}` ([official](https://utswmed-ir.tdl.org/items/460e28c0-7c4c-4d96-9512-ef0ec7c40018)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This is the university's own repository, and the tool takes every public item in it. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** Research data is in another place, [the UT Southwestern collection](https://dataverse.tdl.org/dataverse/utswmed) in the Texas Data Repository. The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://utsouthwestern.libguides.com/utswrdr/quick-start-guide) as its source. That service refused our request for its robots.txt on 23 December with HTTP 403 ([receipt](../receipts/093.json)), so it is no way around the hold. If the Texas Digital Library agrees, the tool for UT Health San Antonio (093) can search this collection too, with settings of its own.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- Library submission form: submissions 'will be publicly available via Internet access through the repository'; copyright stays with its holder. ([official](https://library.utsouthwestern.edu/main/instrepostform.aspx))
- Most electronic theses have a default two-year embargo from the date of the degree: 'These embargoed ETDs are unavailable until the embargo expires.' Recent theses may therefore be missing from results. ([official](https://utswmed-ir.tdl.org/communities/8ce580a3-8864-40c8-9ad9-3cf29ec165fa))
- TDL's notes from a session in June 2026 say that it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts we saw name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- For the DSpace sites that TDL hosts, no published rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([where we looked](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- This host's robots.txt was not read. DSpace's default file asks all robots to stay off the /search pages and some listing pages. It has no rule for /server and no crawl delay. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9.3/src/robots.txt.ejs))
- TDL documents OAI-PMH as the way outside systems harvest these repositories and lists it as on by default. It gives lists and exact records but has no keyword search. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- Requests for access go to TDL's help desk, support@tdl.org. The office is closed from 23 December 2026 to 1 January 2027, and the help desk is back on 4 January. ([official](https://tdl.org/))

## Still open

- What was behind the hold of 21 December?
- Two other sites on this service refused us: Baylor's on 20 December (HTTP 403, [run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)) and the Texas Data Repository on 23 December (HTTP 403, [receipt](../receipts/093.json)). Does whatever refused them cover this site too?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
