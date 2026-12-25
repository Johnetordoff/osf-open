# 108 · UC San Francisco

**Passed on 25 December 2026 (UTC) by decision of the project owner, John Tordoff, who accepted a title checked by a person, for a search by keyword only.** On 24 December 2026, one run searched eScholarship, UC San Francisco, found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: `escholarship.org` answered our client with HTTP 403 there. John Tordoff opened it on 24 December 2026 and the title matched. Search matches an item's own keywords, not its title or text, so it misses items that have none.

## What failed

- **No request for this campus was on record before 23 December 2026.** On 21 December the tracker listed it as a candidate for the existing eScholarship tool, at no more than two requests a minute ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), and asked to "enforce exact campus membership on lookup" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897646371)).
- **23 December, 21:24:46 UTC: the public page refused our program.** Search and lookup had just worked on eScholarship's interface for programs. The item page answered HTTP 403 from CloudFront, the service in front of the site.
- **24 December, about 03:00 UTC: our check of page 2 had proved nothing.** Every answer of eScholarship starts with the first record, and the tool cuts out the page. The first search here finds only two records. After asking for the first ten, the check had asked for the first two again and taken the second as page 2, so comparing the answers could not fail. The present check asks for page 2 of ten, which has to bring records that page 1 did not have.

## Root cause

The tool for this campus was never run before 23 December 2026. The tracker gives conditions, not a reason: one limit of two requests a minute for all UC campuses together, a check for active holds, and proof that a record belongs to the campus. We found no hold on eScholarship on record. The site's public source code shows how to get that proof. No refusal of the search is on record.

Confidence: medium. Confirmed on 24 December 2026: search, lookup and page 2 worked.

## Correction

The tool searches the campus's own part of eScholarship by keyword, because eScholarship offers programs no title or full-text search. It keeps to the shared limit on each computer, for our four UC campuses together: Berkeley, San Francisco, Santa Barbara and Santa Cruz. The project's five hosted UC tools (Davis, Irvine, Merced, Riverside and San Diego) share a limit of their own ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), so all nine together can ask more often than twice a minute.

Built: `ucsf_escholarship_search` and `ucsf_escholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Decide how all UC tools of the project together keep eScholarship's limit of two requests a minute.

## Live check

- **23 December 2026, 21:24:46 UTC, no pass with an earlier version.** 4 requests, last answer HTTP 403. Not shown: second page, title on the public page. The check of page 2 asked for the same first records again, which proves nothing. Since then the code that all tools share has changed.
- **24 December 2026, 00:31:30 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: second page, title on the public page. The check of page 2 asked for the same first records again, which proves nothing. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 03:50:19 UTC, no pass.** 4 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "Assessment of the Prevalence and Impact of Social Determinants of Health in Successful Newly Licensed Registered Nurses While in School".

Every request, with its time, address and HTTP status: [receipts/108.json](../receipts/108.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://escholarship.org/uc/item/9g6346d8) and compares its title with "Assessment of the Prevalence and Impact of Social Determinants of Health in Successful Newly Licensed Registered Nurses While in School".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Assessment of the Prevalence and Impact of Social Determinants of Health in Successful Newly Licensed Registered Nurses While in School](https://escholarship.org/uc/item/9g6346d8), with the search "social determinants of health, nursing students"
- [The children's brain tumor network (CBTN) - Accelerating research in pediatric central nervous system tumors through collaboration and open science](https://escholarship.org/uc/item/5jd0x77q), with the search "brain neoplasms"

## Repository and search

| | |
| --- | --- |
| Official repository | [eScholarship, UC San Francisco](https://escholarship.org/uc/ucsf) ([official](https://www.library.ucsf.edu/news/open-access-to-ucsf-theses-dissertations/)) |
| Software | eScholarship's own software, by the California Digital Library (CDL) ([its public source code](https://github.com/eScholarship/escholapi)) |
| Search | `GET https://escholarship.org/graphql?query={unit(id:"ucsf"){items(first:5,tags:["keyword:social determinants of health","keyword:nursing students"]){total nodes{id status title published authors(first:5){total nodes{name}}}}}}` ([official](https://help.escholarship.org/support/solutions/articles/9000147730)) |
| Exact record | `GET https://escholarship.org/graphql?query={item(id:"ark:/13030/qt9g6346d8"){id status title published authors(first:30){total nodes{name}} units{id parents{id parents{id parents{id parents{id parents{id parents{id }}}}}}}}}` ([its public source code](https://github.com/eScholarship/escholapi/blob/744b8c68e45780d85df87383351ca86cbba40966/lib/access/accessSchema.rb#L1258)) |
| Public page | `https://escholarship.org/uc/item/{the 8 characters after qt}` ([its public source code](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/jsx/pages/ItemPage.jsx)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above, shown here without URL encoding.

**Keeping to this university.** All UC campuses share eScholarship. Every search is limited to this campus. A lookup succeeds only if the campus is among the item's units or their parents.

**Other sources.** The university's researchers can publish their data at [Dryad](https://datadryad.org/). The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://libraryhelp.ucsf.edu/hc/en-us/articles/9656580509463-What-is-the-Dryad-Data-Repository) as its source. Dryad refused the first search of our earlier tool for UC Berkeley on 23 December with HTTP 403 ([receipt](../receipts/101.json)), so we have not asked it about this university. The likely cause was the address of our test environment: on 25 December the project's [Finder for UC Berkeley Research Data](../../plugins/finder-for-uc-berkeley-research-data/README.md), which searches Dryad, passed its live check on GitHub ([run](https://github.com/Johnetordoff/osf-open/actions/runs/51696985149)). A Finder like it could cover this university's data too.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- "Due to ongoing issues related to LLM training, eScholarship currently rate limits API access to 2 request per minute. If you require a higher rate limit, contact us." (undated; an older copy says there is no set maximum, so follow the stricter text) ([official](https://help.escholarship.org/support/solutions/articles/9000223035))
- "Please do not abuse the API with thousands of requests per hour for hours at a time." ([official](https://help.escholarship.org/support/solutions/articles/9000147730))
- API terms: "CDL may restrict or revoke your access if such action is necessary to maintain the integrity of eScholarship services." ([official](https://help.escholarship.org/support/solutions/articles/9000223036))
- Site terms: "you are welcome to use eScholarship content for text mining via our public API, so long as you respect the eScholarship API Terms of Use". ([official](https://escholarship.org/terms))
- Notice of September 15, 2026: "ongoing, unscheduled, intermittent outages" affecting the website, the API and OAI-PMH, caused by "bot swarms". The site may be taken down on purpose to contain costs, and visitors may be asked to verify they are human. No permanent fix. ([official](https://help.escholarship.org/support/solutions/articles/9000276571))
- Open metadata policy encourages use of titles, authors and dates through OAI-PMH or the API; abstracts are excluded, so do not republish them. ([official](https://help.escholarship.org/support/solutions/articles/9000210775))
- The site's public code answers a request for robots.txt with two rules for all programs: stay out of `/search`, and leave 4 seconds between requests. This rules out the website's own title search for a tool. It leaves `/graphql`, which the tool uses, and `/uc/item` open. Our tool keeps to two requests a minute, at least four seconds apart. We asked for the live file on 23 December 2026 at 22:24 UTC, and the site refused with HTTP 403 ([receipt](../receipts/109.json)). ([official](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/server.rb#L387))
- An outside project's test used an eScholarship page until 13 October 2026. Then it moved to another site, because eScholarship "is now behind an AWS WAF CAPTCHA", a check for robots. On 23 and 24 December 2026 the interface for programs, `/graphql`, showed our requests no such check. An item page and robots.txt answered HTTP 403 (receipts [108](../receipts/108.json) and [109](../receipts/109.json)). ([outside source](https://github.com/sul-dlss-labs/doi-pdf/blob/328b933fd168287d4bbdfc953a1b11bcb9da9897/tests/test_browser.py#L130))
- The project's tracker says OAI-PMH is restricted during upgrades. No official text saying so was found in repeated searches, so treat OAI-PMH as off limits until the provider confirms it. ([where we looked](https://help.escholarship.org/support/solutions/articles/9000133474))

## Still open

- eScholarship offers programs no title or full-text search. The project owner accepted a search by keyword, but it misses every item that has no keywords. At UC Santa Cruz, 18,241 of the 20,933 public items had keywords on 24 December 2026, so a search can find 87% of them ([receipt](../receipts/110.json)). We did not count this campus. One of our test records at UC Santa Cruz, [a thesis in economics](https://escholarship.org/uc/item/0n95f6v3), has none, only a subject. eScholarship can filter by subject too. Should a later version ask for both?
- Does eScholarship count its limit per caller or for everyone together? In the second case all UC tools of the project need one common count.
- Would eScholarship let a program read its item pages? It refused the check there, although its interface for programs had just answered.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
