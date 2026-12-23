# 007 · Boston College

**Built, not checked live.** The tool for the Law School's repository, LIRA, is built and passes its offline tests. The live check has not run yet. LIRA holds Law School work only, so the project owner decides whether it can stand for Boston College.

## What failed

- **20 December 2026, 06:37:20 UTC: refused.** `GET https://ur.bc.edu/oai/request?verb=ListRecords&metadataPrefix=oai_dc` answered HTTP 403 after 91 ms ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). The log kept neither headers nor body.
- **20 December: challenged elsewhere.** Harvard Dataverse holds some Boston College data. Search and lookup worked there, but the record page answered HTTP 202, the sign of a check for robots. The project put that source on hold ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947)).
- **23 December, 18:39:56 UTC: outage, and our mistake.** We sent one search to Harvard Dataverse before we had connected it to that hold. It answered HTTP 301 to an outage page. We have sent nothing there since ([receipt](../receipts/007.json)).

## Root cause

Two separate refusals. At ur.bc.edu, either public harvesting is switched off or a filter refused us. The log cannot tell which. At Harvard Dataverse, the 202 fits the silent check for robots that its developers describe.

Confidence: medium. To confirm: Boston College Libraries say whether harvesting at ur.bc.edu is meant to be public.

## Correction

Leave ur.bc.edu and Harvard's record pages alone: both refuse programs. Ask Boston College Libraries for a documented search address. Meanwhile the tool searches LIRA, the Law School's open repository, which has no recorded refusal.

Built: `boston_college_law_lira_search` and `boston_college_law_lira_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

- **2026-12-23T18:39:56Z, no pass with an earlier tool for Boston College Dataverse.** 1 request, last answer HTTP 301. Not shown: known record found by search, same record by lookup, second page, title on the public page.

Every request and answer: [receipts/007.json](../receipts/007.json).

Known public records for the check:

- [Coytee Spring after Being Bulldozed](https://dashboard.lira.bc.edu/records/6h2n3-y2f05), with the search "coytee spring bulldozed"
- [Destroyed Wooden Structure, Little Tennessee River](https://dashboard.lira.bc.edu/records/0m442-yqw47), with the search "destroyed wooden structure Tennessee River"

## Repository and search

| | |
| --- | --- |
| Official repository | [University Repository at Boston College (URBC)](https://ur.bc.edu/) ([official](https://ur.bc.edu/policies)) |
| Searched instead | [LIRA@BC Law](https://lira.bc.edu) |
| Software | Paradigm Repositories, built on InvenioRDM. `ur.bc.edu` runs on Islandora. ([official](https://www.born-digital.com/news/launched-university-repository-at-boston-college)) |
| Search | `GET https://dashboard.lira.bc.edu/api/records?q=coytee+spring+bulldozed&size=5&page=1` ([usual for this software, not confirmed here](https://github.com/paradigm-publishing/Repositories/issues/25)) |
| Exact record | `GET https://dashboard.lira.bc.edu/api/records/6h2n3-y2f05` ([usual for this software, not confirmed here](https://inveniordm.docs.cern.ch/reference/rest_api_drafts_records/)) |
| Public page | `https://dashboard.lira.bc.edu/records/{id}` ([official](https://dashboard.lira.bc.edu/records/0m442-yqw47)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only the Law School's work. A lookup succeeds only if the record is published and public.

**Other sources.** Harvard Dataverse holds some Boston College data. It is on hold, because its record pages check for robots.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- A Harvard Dataverse developer on its public tracker, 19 May 2026: even new GoogleBot addresses 'need to be whitelisted w/ LTS/HUIT for silent challenges'. HUIT is Harvard's IT department. ([official](https://github.com/IQSS/dataverse.harvard.edu/issues/445))
- Harvard's stability plan, 25 June 2025: traffic is managed with 'silent challenges and other HUIT-enforced anti-bot measures'. ([official](https://github.com/IQSS/dataverse.harvard.edu/issues/380))
- Amazon's firewall answers a challenged request with status 202 and the header x-amzn-waf-action: challenge. An outside user recorded exactly that from dataverse.harvard.edu on 11 August 2026 (gregreen/dustmaps issue 54). ([official](https://docs.aws.amazon.com/waf/latest/developerguide/waf-captcha-and-challenge-actions.html))
- Harvard's API terms: do not misrepresent your or your application's identity; Harvard may restrict use it finds unreasonable. No number is given, and no rule on landing pages was found. ([official](https://support.dataverse.harvard.edu/harvard-dataverse-api-terms-use))
- URBC's policies page allows free reuse of metadata for non-commercial purposes. No harvesting, API or robots rule was found. ([official](https://ur.bc.edu/policies))
- LIRA's terms allow non-commercial research use, including 'data and text-mining'. No API, robots or request-limit rule was found. ([official](https://lira.bc.edu/terms-of-use))

## Still open

- May the Law School's repository stand for Boston College?
- Does its search answer without a key?
- Is harvesting at ur.bc.edu switched off, or did a filter refuse us?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
