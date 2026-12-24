# 007 · Boston College

**On hold: closed to programs.** The tool for the Law School's repository, LIRA, is built and passes its offline tests. LIRA's robots.txt asks all programs to stay out of `/api`, the address that the tool uses, so it is switched off until the Law Library agrees. LIRA is the Law School's repository only, so the project owner decides whether it can stand for Boston College.

## What failed

- **20 December 2026, 06:34:59 UTC: nothing in an index.** OpenAIRE, an outside index of repositories, returned no records for this one ([run 50591840344](https://github.com/Johnetordoff/osf-open/actions/runs/50591840344)). That says nothing about the repository itself.
- **20 December 2026, 06:37:20 UTC: refused.** `GET https://ur.bc.edu/oai/request?verb=ListRecords&metadataPrefix=oai_dc` answered HTTP 403 after 91 ms ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). The log kept neither headers nor body. The log does not print the address. [The script](https://github.com/Johnetordoff/osf-open/blob/59a4844489bc993d5b90f199d60f4c5c838ae639/institutional-finders/r1_openaire_probe.py) builds it. It ran on a GitHub cloud machine and named itself `IndependentResearchFinderQA/0.1`.
- **20 December: challenged elsewhere.** Harvard Dataverse holds some Boston College data. Search and lookup worked there, but the record page answered HTTP 202, the sign of a check for robots. The project put its Finder for that data, `boston-college-dataverse`, on hold ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947)).
- **23 December, 14:19:18 UTC: held back.** A live run of the project's checks sent nothing for Boston College, because the project's Finder for its Harvard Dataverse data is on hold ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549), line `blocked boston-college-dataverse preflight source_page_hold`). In the same run, the check of Harvard Dataverse itself had failed a minute earlier.
- **23 December, 18:39:56 UTC: outage, and our mistake.** We sent one search to Harvard Dataverse before we had connected it to that hold. It answered HTTP 301 to Harvard's status page, which reports an outage since 22 December ([status](https://support.dataverse.harvard.edu/status)). We have sent nothing there since ([receipt](../receipts/007.json)).
- **23 December, 21:59:59 UTC: closed to programs.** The robots.txt of LIRA, the Law School's repository, closes `/api` and `/search` to all programs. Our tool needs `/api` ([receipt](../receipts/007.json)).

## Root cause

Two sites refused or challenged us, and the third is closed to programs. ur.bc.edu refused our only request there: either the site's public feed for programs (harvesting) is switched off, or a filter refused us. The log cannot tell which. At Harvard Dataverse, search and lookup worked on 20 December, but the record page answered 202. That fits the silent check for robots that its developers describe, but no headers were kept. LIRA, the Law School's repository, is open to people, but its robots.txt closes its search to programs.

Confidence: medium. To confirm: Boston College Libraries say whether harvesting at ur.bc.edu is meant to be public.

## Correction

For Boston College, send nothing more to ur.bc.edu or to Harvard Dataverse: the first refused us, and the project's Finder for the second is on hold. Ask Boston College Libraries for a documented search address. The tool that we built searches LIRA, the Law School's open repository, but its robots.txt closes the search to programs, so ask there too.

Built: `boston_college_law_lira_search` and `boston_college_law_lira_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Boston College Law Library, lawresearchhelp@bc.edu ([contact](https://dashboard.lira.bc.edu/help)), whether a small read-only tool may use LIRA's `/api`. When it agrees and the project owner lifts the hold, run one live check. The owner also says whether LIRA may stand for Boston College. For the campus repository, ask Boston College Libraries, urbc-ggroup@bc.edu.

## Live check

- **23 December 2026, 18:39:56 UTC, no pass with an earlier tool for Boston College Dataverse.** 1 request, last answer HTTP 301. Not shown: known record found by search, same record by lookup, second page, title on the public page.
- **23 December 2026, 21:59:59 UTC, one request.** We asked LIRA for its robots.txt. It closes `/api` and `/search` to all programs and asks for 10 seconds between requests. HTTP 200.

Every request, with its time, address and HTTP status: [receipts/007.json](../receipts/007.json). The text of the answers is not kept there. The site's rules close the tool's address, so the check of the tool has not run.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [A Whole-of-Government Approach to Increasing Worker Power](https://dashboard.lira.bc.edu/records/ygdzk-gw008), with the search "whole-of-government approach worker power"
- [Overtaking Mutual Funds: The Hidden Rise and Risk of Collective Investment Trusts](https://dashboard.lira.bc.edu/records/7x5r6-w4996), with the search "mutual funds"

## Repository and search

| | |
| --- | --- |
| Official repository | [University Repository at Boston College (URBC)](https://ur.bc.edu/) ([official](https://ur.bc.edu/policies)) |
| Searched instead | [LIRA@BC Law](https://lira.bc.edu) |
| Software | Paradigm Repositories ([supplier](https://www.paradigmpublishingservices.com/partners)), built on InvenioRDM ([the site](https://dashboard.lira.bc.edu/)). `ur.bc.edu` runs on Islandora ([supplier](https://www.born-digital.com/news/launched-university-repository-at-boston-college)). |
| Search | `GET https://dashboard.lira.bc.edu/api/records?q=whole+of+government+approach+worker+power&size=5&page=1` ([usual for this software, not confirmed here](https://repositories.support.ubiquity.pub/article/278-invenio-rdm-search-guide)) |
| Exact record | `GET https://dashboard.lira.bc.edu/api/records/ygdzk-gw008` ([usual for this software, not confirmed here](https://inveniordm.docs.cern.ch/reference/rest_api_drafts_records/)) |
| Public page | `https://dashboard.lira.bc.edu/records/{id}` ([official](https://dashboard.lira.bc.edu/records/ygdzk-gw008)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds the Law School's own work and its law reviews, which also print authors from other universities. So a result means "held by Boston College Law School's repository", not "by Boston College". A lookup succeeds only if the record is published and public.

**Other sources.** Harvard Dataverse holds some Boston College data. The project's Finder for that data is on hold, because the record page answered HTTP 202, the sign of a check for robots. If LIRA answers a lookup with HTTP 403, for example for a restricted record, the tool stops asking for an hour.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- LIRA's robots.txt closes `/search`, `/api`, `/uploads`, `/records/*/preview` and the account and administration pages to all programs, and asks for 10 seconds between requests. The tool needs `/api`. We read it on 23 December 2026. ([official](https://dashboard.lira.bc.edu/robots.txt))
- A Harvard Dataverse developer on its public tracker, 19 May 2026: even new GoogleBot addresses 'need to be whitelisted w/ LTS/HUIT for silent challenges'. HUIT is Harvard's IT department. ([official](https://github.com/IQSS/dataverse.harvard.edu/issues/445))
- Harvard's stability plan, 25 June 2025: traffic is managed with 'silent challenges and other HUIT-enforced anti-bot measures'. ([official](https://github.com/IQSS/dataverse.harvard.edu/issues/380))
- Amazon's firewall answers a challenged request with status 202 and the header x-amzn-waf-action: challenge. ([official](https://docs.aws.amazon.com/waf/latest/developerguide/waf-captcha-and-challenge-actions.html))
- An outside user recorded exactly that from dataverse.harvard.edu, on an API address, on 11 August 2026. That project then changed its client name to get through. We do not do that. ([outside source](https://github.com/gregreen/dustmaps/issues/54))
- Harvard's API terms: do not misrepresent your or your application's identity; Harvard may restrict use it finds unreasonable. No number is given, and no rule on landing pages was found. ([official](https://support.dataverse.harvard.edu/harvard-dataverse-api-terms-use))
- URBC's policies page allows free reuse of metadata for non-commercial purposes. No harvesting, API or robots rule was found. ([official](https://ur.bc.edu/policies))
- LIRA's terms allow non-commercial research use, including 'data and text-mining'. We found no rule there on its API or on request limits. ([official](https://lira.bc.edu/terms-of-use))
- The supplier's guide says each collection can be harvested by OAI-PMH, with example addresses of the form dashboard.example.com/oai2d. That gives lists and exact records, not keyword search. LIRA is not named. ([usual for this software, not confirmed here](https://repositories.support.ubiquity.pub/article/302-oai-pmh-sets))
- Harvard's status page, update of 22 December 2026, 12:40 PM: Harvard Dataverse is unavailable, and once back it will "operate in a reduced capacity for the duration of the winter break". ([official](https://support.dataverse.harvard.edu/status))

## Still open

- May the Law School's repository stand for Boston College? The project has already counted law school collections for other universities, among them [Michigan](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umichlaw01/qualified.json), [Minnesota](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/umnlaw01/qualified.json) and [Oklahoma](https://github.com/Johnetordoff/osf-open/blob/44a9813eb980c8e2c15974c8286c895735f92c3a/mcp-registry/r1/oulaw01/qualified.json), and also Cornell ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7914267524)).
- Will the Law Library let a small read-only tool use LIRA's `/api`? Does it answer without a key?
- Is harvesting at ur.bc.edu switched off, or did a filter refuse us?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
