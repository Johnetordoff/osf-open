# 091 · UT San Antonio

**On hold.** The tool for Runner Research Press is built and passes its offline tests. It is switched off until the project owner lifts the hold of 21 December 2026.

## What failed

- **21 December 2026, 00:22 UTC: put on hold, with no recorded failure.** The project held twelve universities together: "no live attempts while denied/challenged or throttled". For this one, no request, address or status code is on record ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

The repository was never tried. Earlier work looked for it in public indexes, but neither OpenAlex nor DataCite lists it. Its own documented search was not considered. The hold gives no reason.

Confidence: medium. To confirm: The owner's record of what led to the hold, or one permitted search.

## Correction

The tool asks the site's own documented search. It needs one permitted live check, once the owner lifts the hold.

Built: `utsa_runner_research_press_search` and `utsa_runner_research_press_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The owner lifts the hold, then one live check. If it is refused, stop and ask the Texas Digital Library and UT San Antonio Libraries.

## Live check

Not run. The project owner's hold of 21 December 2026 is still in force, so no request was sent.

Known public records for the check:

- [The Indiscernibility of Dreams and Reality](https://rrpress.utsa.edu/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426), with the search "indiscernibility dreams reality"
- [Leveraging a Delay Tolerant Network Approach for Critical Network Architectures](https://rrpress.utsa.edu/items/4e04625d-c33b-4285-935b-8d23573bd4ec), with the search "delay tolerant network critical architectures"

## Repository and search

| | |
| --- | --- |
| Official repository | [Runner Research Press](https://rrpress.utsa.edu) ([official](https://lib.utsa.edu/about/policies/runner-research-press-policies)) |
| Software | DSpace 8.3 or later, hosted by the Texas Digital Library ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content)) |
| Search | `GET https://rrpress.utsa.edu/server/api/discover/search/objects?query=indiscernibility+dreams+reality&dsoType=item&page=0&size=5` ([official](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://rrpress.utsa.edu/server/api/core/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426` ([official](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://rrpress.utsa.edu/items/{uuid}` ([official](https://rrpress.utsa.edu/items/dd4233d1-72c8-41ae-bdb0-f8d80cb40426)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's work. A lookup succeeds only if the item is public and has the ID that was asked for.

**Other sources.** The digital archive of UT Health San Antonio belongs to the medical campus, which is a separate entry, 093.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- Library guide: work is 'freely available to a global audience without paywalls or copyright restrictions'. ([official](https://libguides.utsa.edu/OA/RRP))
- Files of many theses from before fall 2023 are only for current UT San Antonio students, faculty and staff. A tool should return records and links, not files. ([official](https://libguides.utsa.edu/rrpress/FAQs))
- TDL lists an OAI-PMH interface among features on by default: 'This allows for external systems to harvest metadata via OAI-PMH and link to content in your site'. Its upgrade notes give the path /server/oai/request. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/DIGREP/pages/997556504/Features+and+options))
- DSpace's standard robots file keeps crawlers off the /search web pages and does not mention /server/api. The live file was not seen. ([usual for this software, not confirmed here](https://github.com/DSpace/dspace-angular/blob/dspace-9_x/src/robots.txt.ejs))
- No published request limit or bot-protection notice from TDL or the library was found. (not found)

## Still open

- What was behind the hold of 21 December?
- Does the Texas Digital Library's filter against robots cover this site?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
