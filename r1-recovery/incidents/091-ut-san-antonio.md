# 091 · UT San Antonio

**On hold.** The tool for Runner Research Press is built and passes its offline tests. It is switched off until the Texas Digital Library agrees and the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). The same comment allows a release as soon as a change in permission and an exact proof are documented. Three of the twelve, [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), were released later that day through collections of their law schools.

## Root cause

As far as the records show, this repository was never tried. Earlier work found no public index that shows only this repository ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/OPENAI-HANDOFF.md#L39)). The hold gives no reason. Baylor's repository, which the Texas Digital Library also hosts, had refused our search the day before. On 23 December the Texas Data Repository, also run there, refused us too.

Confidence: medium. To confirm: The owner's record of what led to the hold, or one permitted search.

## Correction

The tool uses the search that DSpace, the site's software, documents. We have not seen it answer here. The Texas Digital Library has to agree first. After that it needs one live check, once the owner lifts the hold.

Built: `utsa_runner_research_press_search` and `utsa_runner_research_press_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Texas Digital Library, support@tdl.org, and UT San Antonio Libraries, rrpress@utsa.edu, for permission. Two other sites on this service have refused us: Baylor's on 20 December and the Texas Data Repository on 23 December. When they agree and the owner lifts the hold, read https://rrpress.utsa.edu/robots.txt, then run one live check.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [The Indiscernibility of Dreams and Reality](https://rrpress.utsa.edu/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426), with the search "indiscernibility dreams reality"
- [Leveraging a Delay Tolerant Network Approach for Critical Network Architectures](https://rrpress.utsa.edu/items/4e04625d-c33b-4285-935b-8d23573bd4ec), with the search "delay tolerant network critical architectures"

## Repository and search

| | |
| --- | --- |
| Official repository | [Runner Research Press](https://rrpress.utsa.edu) ([official](https://lib.utsa.edu/about/policies/runner-research-press-policies)) |
| Software | DSpace 8.3 or later, hosted by the Texas Digital Library (TDL) ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content)) |
| Search | `GET https://rrpress.utsa.edu/server/api/discover/search/objects?query=indiscernibility+dreams+reality&dsoType=item&page=0&size=5` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://rrpress.utsa.edu/server/api/core/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://rrpress.utsa.edu/items/{uuid}` ([official](https://rrpress.utsa.edu/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This is the university's own repository, and the tool takes every public item in it. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** The digital archive of UT Health San Antonio belongs to the medical campus. The two universities merged on 1 September 2025 ([library notice](https://library.uthscsa.edu/merger/)), but the project's list of 187 top research universities (R1) still counts them separately, as 091 and 093.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- Library guide: work is 'freely available to a global audience without paywalls or copyright restrictions'. ([official](https://libguides.utsa.edu/OA/RRP))
- Files of many theses from before fall 2023 are only for current UT San Antonio students, faculty and staff. A tool should return records and links, not files. ([official](https://libguides.utsa.edu/rrpress/FAQs))
- TDL lists an OAI-PMH interface among features on by default: 'This allows for external systems to harvest metadata via OAI-PMH and link to content in your site'. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- TDL's upgrade notes give the path of that interface: /server/oai/request. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/3262382081/DSpace+7+Upgrade+FAQs+Summer+Fall+2023))
- DSpace's standard robots file keeps crawlers off the /search web pages and does not mention /server/api. The live file was not seen. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9_x/src/robots.txt.ejs))
- No rule from the library itself on programs or request limits was found. ([where we looked](https://rrpress.utsa.edu/))
- TDL's notes from a session in June 2026 say that it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts we saw name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- For the DSpace sites that TDL hosts, no published rule was found on cloud addresses, request limits or use of the REST API. Its systems page describes Amazon hosting, with one server per repository, but no firewall or limit. ([where we looked](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/1002504285))
- Requests for access go to TDL's help desk, support@tdl.org. The office is closed from 23 December 2026 to 1 January 2027, and the help desk is back on 4 January. ([official](https://tdl.org/))

## Still open

- What was behind the hold of 21 December?
- Two other sites on this service refused us: Baylor's on 20 December (HTTP 403, [run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)) and the Texas Data Repository on 23 December (HTTP 403, [receipt](../receipts/093.json)). Does whatever refused them cover this site too?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
