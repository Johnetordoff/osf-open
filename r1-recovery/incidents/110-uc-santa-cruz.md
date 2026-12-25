# 110 · UC Santa Cruz

**Passed on 25 December 2026 (UTC) by decision of the project owner, John Tordoff, who accepted a title checked by a person, for a search by keyword only.** On 24 December 2026, one run searched eScholarship, UC Santa Cruz, found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: eScholarship refused such a page for UC San Francisco with HTTP 403. John Tordoff opened it on 24 December 2026 and the title matched. Search matches an item's own keywords, not its title or text, so it misses items that have none.

## What failed

- **No request for this campus was on record before 24 December 2026.** On 21 December the tracker listed it as a candidate for the existing eScholarship tool, at no more than two requests a minute ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), and asked to "enforce exact campus membership on lookup" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897646371)).
- **24 December, 00:27:23 UTC: the live check did not find the known record.** eScholarship answered HTTP 200 with one record, [a paper by the thesis's author](https://escholarship.org/uc/item/8n19z338), and not the thesis that the check looks for. The search was right and the check was wrong. We had taken its two search words from a web search result for the thesis's PDF. A single request at 00:32:34 UTC showed that eScholarship keeps other keywords for the thesis, and those two for the paper ([receipt](../receipts/110.json)). The same request showed that our second test record has no keywords at all, so this kind of search cannot find it. We have replaced both test searches.
- **24 December, 01:32:25 UTC: page 2 not reached.** With the new test search the check found the known record, and the lookup gave the same one. The search had a single result, so page 2 needed a second search. Our own limit of 5 requests an hour to one site left no room for it, by ten seconds, and the check stopped. The site refused nothing ([receipt](../receipts/110.json)).
- **24 December, about 03:00 UTC: our check of page 2 had proved nothing.** Every answer of eScholarship starts with the first record, and the tool cuts out the page. So for page 2 of five the check had sent the same request as for page 1 of ten, and comparing the two could not fail. The present check asks for page 2 of ten, which has to bring records that page 1 did not have.

## Root cause

The tool for this campus was never run before 24 December 2026. The tracker gives conditions, not a reason: one limit of two requests a minute for all UC campuses together, a check for active holds, and proof that a record belongs to the campus. We found no hold on eScholarship on record. The site's public source code shows how to get that proof. No refusal of the search is on record.

Confidence: medium. Confirmed on 24 December 2026: search, lookup and page 2 worked.

## Correction

The tool searches the campus's own part of eScholarship by keyword, because eScholarship offers programs no title or full-text search. It keeps to the shared limit on each computer, for our four UC campuses together: Berkeley, San Francisco, Santa Barbara and Santa Cruz. The project's five hosted UC tools (Davis, Irvine, Merced, Riverside and San Diego) share a limit of their own ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), so all nine together can ask more often than twice a minute.

Built: `ucsc_escholarship_search` and `ucsc_escholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Decide how all UC tools of the project together keep eScholarship's limit of two requests a minute.

## Live check

- **24 December 2026, 00:27:31 UTC, no pass with an earlier version.** 1 request, last answer HTTP 200. Not shown: known record found by search, same record by lookup, second page, title on the public page. Since then the code that all tools share has changed.
- **24 December 2026, 00:32:34 UTC, one request.** We asked eScholarship for the keywords of three known records. The thesis of the live check has "climate change", "Disease Ecology", "mosquito borne disease", "mosquito evolution" and "temperature tolerance". The paper that the check had found instead has "Thermal response" and "Vector-borne disease" among many others. Our second test record, [a thesis in economics](https://escholarship.org/uc/item/0n95f6v3), has none. HTTP 200.
- **24 December 2026, 01:27:31 UTC, one request.** We asked how many of the campus's public items have keywords: 18,241 of 20,933, which is 87%. Subjects are on 3,536. HTTP 200.
- **24 December 2026, 01:32:25 UTC, no pass with an earlier version.** 2 requests, last answer HTTP 200. Not shown: second page, title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 02:35:51 UTC, no pass with an earlier version.** 4 requests, last answer HTTP 200. Not shown: second page, title on the public page. The check of page 2 asked for the same first records again, which proves nothing. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.
- **24 December 2026, 06:57:34 UTC, no pass.** 4 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "The Influence Of Climate Change And Evolution On Mosquito Life History Traits And Pathogen Transmission".

Every request, with its time, address and HTTP status: [receipts/110.json](../receipts/110.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://escholarship.org/uc/item/4gj774jj) and compares its title with "The Influence Of Climate Change And Evolution On Mosquito Life History Traits And Pathogen Transmission".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [The Influence Of Climate Change And Evolution On Mosquito Life History Traits And Pathogen Transmission](https://escholarship.org/uc/item/4gj774jj), with the search "mosquito evolution"
- [Geographic variation in the response of Culex pipiens life history traits to temperature](https://escholarship.org/uc/item/8n19z338), with the search "climate change"

## Repository and search

| | |
| --- | --- |
| Official repository | [eScholarship, UC Santa Cruz](https://escholarship.org/uc/ucsc) ([official](https://guides.library.ucsc.edu/etds)) |
| Software | eScholarship's own software, by the California Digital Library (CDL) ([its public source code](https://github.com/eScholarship/escholapi)) |
| Search | `GET https://escholarship.org/graphql?query={unit(id:"ucsc"){items(first:5,tags:["keyword:mosquito evolution"]){total nodes{id status title published authors(first:5){total nodes{name}}}}}}` ([official](https://help.escholarship.org/support/solutions/articles/9000147730)) |
| Exact record | `GET https://escholarship.org/graphql?query={item(id:"ark:/13030/qt4gj774jj"){id status title published authors(first:30){total nodes{name}} units{id parents{id parents{id parents{id parents{id parents{id parents{id }}}}}}}}}` ([its public source code](https://github.com/eScholarship/escholapi/blob/744b8c68e45780d85df87383351ca86cbba40966/lib/access/accessSchema.rb#L1258)) |
| Public page | `https://escholarship.org/uc/item/{the 8 characters after qt}` ([its public source code](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/jsx/pages/ItemPage.jsx)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above, shown here without URL encoding.

**Keeping to this university.** All UC campuses share eScholarship. Every search is limited to this campus. A lookup succeeds only if the campus is among the item's units or their parents.

**Other sources.** The university's researchers can publish their data at [Dryad](https://datadryad.org/). The project's [list of institutions](https://github.com/Johnetordoff/osf-open/blob/f535b9a651ec4d8a27d2585816bee5c9e80b2f2a/study-ledger/review/institutions.json) has named it since 24 December 2026, with [this library page](https://library.ucsc.edu/news/the-new-dryad-is-here) as its source. Dryad refused the first search of our earlier tool for UC Berkeley on 23 December with HTTP 403 ([receipt](../receipts/101.json)), so we have not asked it about this university. The likely cause was the address of our test environment: on 25 December the project's [Finder for UC Berkeley Research Data](../../plugins/finder-for-uc-berkeley-research-data/README.md), which searches Dryad, passed its live check on GitHub ([run](https://github.com/Johnetordoff/osf-open/actions/runs/51696985149)). A Finder like it could cover this university's data too.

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

- eScholarship offers programs no title or full-text search. The project owner accepted a search by keyword, but it misses every item that has no keywords. At UC Santa Cruz, 18,241 of the 20,933 public items had keywords on 24 December 2026, so a search can find 87% of them ([receipt](../receipts/110.json)). One of our test records at UC Santa Cruz, [a thesis in economics](https://escholarship.org/uc/item/0n95f6v3), has none, only a subject. eScholarship can filter by subject too. Should a later version ask for both?
- Does eScholarship count its limit per caller or for everyone together? In the second case all UC tools of the project need one common count.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
