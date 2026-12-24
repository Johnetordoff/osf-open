# 101 · UC Berkeley

**Search and lookup work, and a person confirmed the title.** On 24 December 2026, one run searched eScholarship, UC Berkeley, found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: eScholarship refused such a page for UC San Francisco with HTTP 403. John Tordoff opened it on 24 December 2026 and the title matched. Search matches an item's own keywords, not its title or text, so it misses items that have none. The project's directory lists Dryad for this university, so the project owner decides whether eScholarship may stand for it.

## What failed

- **No request for this university was on record before 23 December 2026.** In the project's queue of 20 December it is number 7 of 22: "Verify institution-scoped Dryad records; no unscoped duplication" ([queue](https://github.com/Johnetordoff/osf-open/blob/9a223d110ac9c2a80416379b64d98c0f648f7bde/institutional-finders/QUEUE.md#L13)).
- **21 December: left for later.** The tracker named it last in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say which holds, or whether that means Berkeley.
- **23 December, 22:15:09 UTC: refused by Dryad.** Our earlier tool searched Dryad for data with a Berkeley author. The first search of its live check answered HTTP 403, as plain text, and the check stopped there. Dryad's robots.txt, read four minutes earlier, leaves the address open ([receipt](../receipts/101.json)).
- **24 December, 03:18:01 UTC: no answer from eScholarship.** To choose test searches, we put ten searches for four campuses into one request. That was too much: no answer came within 30 seconds. It was not a refusal, and we will not send such a request again ([receipt](../receipts/101.json)).

## Root cause

The project's directory lists Dryad for this university, a service for research data that many universities share. The project had no Berkeley version of its Dryad tool. That waited for a sure way to keep results to Berkeley. On 23 December 2026 we built one, and Dryad refused its first search with HTTP 403. The likely cause is the shared internet address of our test environment: Dryad's [public code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/config/initializers/rack_attack.rb#L67-L128) sends this kind of answer to addresses that it has blocked, whatever the program calls itself. The project's general Dryad Finder passed search and lookup the same day from another address, before our refusal ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549), line `pass dryad complete`) and after it ([run 51465151354](https://github.com/Johnetordoff/osf-open/actions/runs/51465151354), line `pass local-dryad complete`). Both runs as a whole are marked failed because of other repositories, and neither had a filter for a university. Berkeley's own articles and theses are in another place, eScholarship, the repository of the University of California. No request for Berkeley's part of it was on record before 24 December 2026.

Confidence: medium. Confirmed on 24 December 2026: search, lookup and page 2 worked on eScholarship.

## Correction

The tool searches the campus's own part of eScholarship by keyword, because eScholarship offers programs no title or full-text search. It takes the place of our earlier tool for Dryad data with a Berkeley author, which stays switched off ([its last settings](https://github.com/Johnetordoff/osf-open/blob/64197b857833966b99896b98b641b64f250d7a7a/r1-recovery/campuses.json#L420-L442)). It keeps to the shared limit on each computer, for our four UC campuses together: Berkeley, San Francisco, Santa Barbara and Santa Cruz. The project's five hosted UC tools (Davis, Irvine, Merced, Riverside and San Diego) share a limit of their own ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), so all nine together can ask more often than twice a minute.

Built: `ucb_escholarship_search` and `ucb_escholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The title is confirmed. The project owner decides whether that completes the check. The owner also says whether a search by keyword is enough, and whether eScholarship may stand for Dryad, which the project's directory lists.

## Live check

- **23 December 2026, 22:11:12 UTC, one request.** We asked Dryad for its robots.txt. It leaves the address of the search open and asks for 5 seconds between requests. HTTP 200.
- **23 December 2026, 22:15:09 UTC, no pass with an earlier tool for Dryad data with a UC Berkeley author.** 1 request, last answer HTTP 403. Not shown: known record found by search, same record by lookup, second page, title on the public page.
- **24 December 2026, 03:18:01 UTC, one request.** To choose test searches, we put ten searches for four campuses into one request to eScholarship. That was too much for one request, and we will not send such a one again. No answer.
- **24 December 2026, 04:18:08 UTC, one request.** We asked eScholarship for four records by their IDs. All four have the keywords that the new test searches use, and the two for this campus are in Berkeley's part of eScholarship. HTTP 200.
- **24 December 2026, 04:53:26 UTC, no pass.** 4 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "Wildfire smoke impacts on indoor air quality assessed using crowdsourced data in California".

Every request, with its time, address and HTTP status: [receipts/101.json](../receipts/101.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://escholarship.org/uc/item/29x334z7) and compares its title with "Wildfire smoke impacts on indoor air quality assessed using crowdsourced data in California".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Wildfire smoke impacts on indoor air quality assessed using crowdsourced data in California](https://escholarship.org/uc/item/29x334z7), with the search "crowdsourcing, smoke"
- [A scoping review of wildfire smoke risk communications: issues, gaps, and recommendations](https://escholarship.org/uc/item/56k1d7r2), with the search "environmental exposure"

## Repository and search

| | |
| --- | --- |
| Official repository | [eScholarship, UC Berkeley](https://escholarship.org/uc/ucb) ([official](https://www.lib.berkeley.edu/research/scholarly-communication/open-access)) |
| Software | eScholarship's own software, by the California Digital Library (CDL) ([its public source code](https://github.com/eScholarship/escholapi)) |
| Search | `GET https://escholarship.org/graphql?query={unit(id:"ucb"){items(first:5,tags:["keyword:crowdsourcing","keyword:smoke"]){total nodes{id status title published authors(first:5){total nodes{name}}}}}}` ([official](https://help.escholarship.org/support/solutions/articles/9000147730)) |
| Exact record | `GET https://escholarship.org/graphql?query={item(id:"ark:/13030/qt29x334z7"){id status title published authors(first:30){total nodes{name}} units{id parents{id parents{id parents{id parents{id parents{id parents{id }}}}}}}}}` ([its public source code](https://github.com/eScholarship/escholapi/blob/744b8c68e45780d85df87383351ca86cbba40966/lib/access/accessSchema.rb#L1258)) |
| Public page | `https://escholarship.org/uc/item/{the 8 characters after qt}` ([its public source code](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/jsx/pages/ItemPage.jsx)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above, shown here without URL encoding.

**Keeping to this university.** All UC campuses share eScholarship. Every search is limited to this campus. A lookup succeeds only if the campus is among the item's units or their parents.

**Other sources.** [Dryad](https://datadryad.org/) holds research data with a Berkeley author. It refused us, so we send it nothing more until it agrees. If it does, the earlier tool can come back as a second source: its code is still here. The Library Dataverse holds licensed data behind a sign-in, so it does not fit. The project's list for depositing also names the [Berkeley Law Scholarship Repository](https://lawcat.berkeley.edu/collection/Repository). We did not look at it. An index is no substitute here. On 23 December the project built a Finder for this campus on OpenAlex and dropped it 27 minutes later, because the source there holds the DOIs of many publishers ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/OPENAI-HANDOFF.md#L32)).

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
- Dryad: "Anonymous users of the API are limited to 30 requests per minute, and are not allowed to download data files." ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/public/openapi.yml#L8))
- Dryad: robots.txt closes `/search`, `/downloads`, `/share` and `/pots` to all programs and asks for 5 seconds between requests. It leaves `/api/v2`, which our earlier tool used, and `/dataset` open. We read it on 23 December 2026. ([official](https://datadryad.org/robots.txt))
- Dryad: requests that look like an attack, for example for a .php page, get the sender's internet address blocked for a month. A blocked address gets HTTP 403 as plain text for every request to the application, whatever the program calls itself. ([its public source code](https://github.com/datadryad/dryad-app/blob/517da1f3a1707e84c372a1475217899dcfdba1d1/config/initializers/rack_attack.rb#L67-L109))
- Dryad: contact help@datadryad.org, the address that library guides give. ([outside source](https://guides.temple.edu/dryad))

## Still open

- Does the project owner accept eScholarship for this university? The project's directory and its queue of 20 December name Dryad. eScholarship is where the university's articles and theses are. Dryad has research data, and there the project noted on 21 December: "Affiliation is not campus repository proof" ([tracker](https://github.com/Johnetordoff/osf-open/issues/112#issuecomment-7907895063)).
- eScholarship offers programs no title or full-text search. Is a search by keyword enough? It misses every item that has no keywords. At UC Santa Cruz, 18,241 of the 20,933 public items had keywords on 24 December 2026, so a search can find 87% of them ([receipt](../receipts/110.json)). We did not count this campus. One of our test records at UC Santa Cruz, [a thesis in economics](https://escholarship.org/uc/item/0n95f6v3), has none, only a subject. eScholarship can filter by subject too, so a later version could ask for both.
- Does eScholarship count its limit per caller or for everyone together? In the second case all UC tools of the project need one common count.
- Which rule of Dryad refused us, and until when? Its code blocks an address for up to a month after requests that look like an attack, and other programs may have used our address before us.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
