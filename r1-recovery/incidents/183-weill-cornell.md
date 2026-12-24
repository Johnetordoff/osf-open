# 183 · Weill Cornell Medicine

**On hold: human check.** Weill Cornell's repository is part of Cornell's eCommons. An outside report says that it puts a human check in front of programs. The tool is built and limited to Weill Cornell, but switched off.

## What failed

- **On hold by 20 December 2026, 15:43 UTC, because of a challenge.** The tracker says "no direct probes", so the project itself had sent nothing ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947)). On 21 December it added: "Original eCommons and ScholarSpace holds remain; Weill separate" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7914267524)). We read it this way: that day's tools for the law schools of Cornell and George Washington University did not end the holds on the two universities' main repositories, eCommons and ScholarSpace. Weill Cornell counts on its own.
- **Outside report, 17 December: challenged.** Another project's notes say that the API of Cornell's repository answered HTTP 405 with a CAPTCHA ([report](https://github.com/kennylhilljr/research-mcp/issues/44)).

## Root cause

Cornell's repository most likely puts a human check in front of programs. An outside report describes one on this API, which fits the hold in the tracker. We have no answer of our own from this site.

Confidence: medium. To confirm: Cornell University Library says whether its site shows programs a human check at `/server/api`.

## Correction

Send nothing for now. Ask Cornell University Library, through its [feedback form](https://ecommons.cornell.edu/info/feedback), to allow a small read-only client. Also ask which way in it prefers: the search interface for programs (API) or the harvesting feed (OAI-PMH).

Built: `weill_cornell_ecommons_search` and `weill_cornell_ecommons_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Cornell University Library, through its [feedback form](https://ecommons.cornell.edu/info/feedback), for permission. When it agrees and the owner lifts the hold, read https://ecommons.cornell.edu/robots.txt, then run one live check.

## Live check

Not run. The project's challenge hold is still in force, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Digital Reminiscence for Predeath Grief Among Family Caregivers of Patients With Dementia: A Pilot Randomized Clinical Trial](https://ecommons.cornell.edu/items/53f6b380-5b84-4d4d-bcd6-96c78bdc18f0), with the search "predeath grief family caregivers dementia"
- [6 years of data from WCM beneficiaries as a predictor of cost and hospitalization](https://ecommons.cornell.edu/items/bb5760f7-cae0-43b1-b9b3-720fab269b7f), with the search "WCM beneficiaries predictor cost hospitalization"

## Repository and search

| | |
| --- | --- |
| Official repository | [Weill Cornell Medicine community in Cornell eCommons](https://ecommons.cornell.edu/communities/cd8a2b75-935e-4ffc-8fda-5b00877ab0bc) ([official](https://library.weill.cornell.edu/research-support/ecommons-weill-cornells-institutional-repository)) |
| Software | DSpace-CRIS, hosted by 4Science. The exact release is not known. ([official](https://4science.com/cornell-is-live-with-the-new-dspace-cris-platform/)) |
| Search | `GET https://ecommons.cornell.edu/server/api/discover/search/objects?query=predeath+grief+family+caregivers+dementia+AND+location.comm%3A%22cd8a2b75-935e-4ffc-8fda-5b00877ab0bc%22&dsoType=item&page=0&size=5&scope=cd8a2b75-935e-4ffc-8fda-5b00877ab0bc` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/search-endpoint.md)) |
| Exact record | `GET https://ecommons.cornell.edu/server/api/core/items/53f6b380-5b84-4d4d-bcd6-96c78bdc18f0?embed=owningCollection/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity/parentCommunity` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Public page | `https://ecommons.cornell.edu/items/{id}` ([usual for this software, not confirmed here](https://github.com/DSpace/RestContract/blob/2a0f9a4e1726c26b6e79a160e6dc09c82f587e1f/items.md)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Several institutions share this service. Every search is limited to this university's own part of it. A lookup succeeds only if that part owns the item. The search can also show items that another member only shares with it. The lookup decides.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- Another project recorded on 17 December 2026: "MIT, Harvard and Cornell `/server/api` sit behind an AWS WAF captcha (HTTP 405 with `x-amzn-waf-action: captcha`)" when called from its author's computer. A later comment there: "MIT, Harvard and Cornell DSpace return an AWS bot-check page from this host". ([outside source](https://github.com/kennylhilljr/research-mcp/issues/44))
- "eCommons content can be embedded in your unit's website via OAI PMH, the eCommons API, RSS feed, or direct link". It is written for website managers. ([official](https://guides.library.cornell.edu/ecommons/syndication))
- robots template of April 2025, before the platform move, disallows /search, /browse/*, /statistics and the account and admin pages. It does not list /server or /items. The live file was not read. ([its public source code](https://github.com/cul-it/dspace-angular/blob/82e9e145918a3a03325677bd996cbf2fbd495376/src/robots.txt.ejs))
- No statement on automated access or rate limits was seen in the eCommons terms or access policy. ([where we looked](https://guides.library.cornell.edu/ecommons/terms))

## Still open

- Will Cornell allow the client, and on which route?
- Does the new software keep the search field that limits results to Weill Cornell?
- Does `/items/{id}` still lead to the record page? Search results show `/entities/publication/{id}`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
