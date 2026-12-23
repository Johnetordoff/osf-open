# 109 · UC Santa Barbara

**Built, not checked live.** The tool for eScholarship, UC Santa Barbara is built and passes its offline tests. The live check has not run yet. Search matches an item's own keywords, not its title or text.

## What failed

- **No request for this campus was on record before 23 December 2026.** On 21 December the tracker listed it as a candidate for the existing eScholarship tool, at no more than two requests a minute ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)), and asked to "enforce exact campus membership on lookup" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897646371)).

## Root cause

The tool for this campus was never run before 23 December 2026. The tracker gives conditions, not a reason: one limit of two requests a minute for all UC campuses together, and proof that a record belongs to the campus. eScholarship's public source code shows how to get that proof. No refusal of the search is on record.

Confidence: medium. To confirm: One live search and one lookup, within the shared limit.

## Correction

The tool searches the campus's own part of eScholarship by keyword, because eScholarship offers programs no title or full-text search. It keeps to the shared limit on each computer, for all three campuses together.

Built: `ucsb_escholarship_search` and `ucsb_escholarship_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. Nothing was sent to this site yet.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Socio-Sexuality, Self-Reported Physical Formidability, and the Dark Triad: Predictors of Gossip Behavior and Cognitions](https://escholarship.org/uc/item/6kq360ss), with the search "dark triad"
- [Fine-Scale Analyses for Improving Conservation and Sustainability Efforts in Agricultural Landscapes of Neotropical Savannas](https://escholarship.org/uc/item/9g13s66w), with the search "savanna"

## Repository and search

| | |
| --- | --- |
| Official repository | [eScholarship, UC Santa Barbara](https://escholarship.org/uc/ucsb) ([official](https://guides.library.ucsb.edu/c.php?g=546777&p=7007668)) |
| Software | eScholarship's own software, by the California Digital Library (CDL) ([its public source code](https://github.com/eScholarship/escholapi)) |
| Search | `GET https://escholarship.org/graphql?query={unit(id:"ucsb"){items(first:5,tags:["keyword:dark triad"]){total nodes{id status title published authors(first:5){total nodes{name}}}}}}` ([official](https://help.escholarship.org/support/solutions/articles/9000147730)) |
| Exact record | `GET https://escholarship.org/graphql?query={item(id:"ark:/13030/qt6kq360ss"){id status title published authors(first:30){total nodes{name}} units{id parents{id parents{id parents{id parents{id parents{id parents{id }}}}}}}}}` ([its public source code](https://github.com/eScholarship/escholapi/blob/744b8c68e45780d85df87383351ca86cbba40966/lib/access/accessSchema.rb#L1258)) |
| Public page | `https://escholarship.org/uc/item/{the 8 characters after qt}` ([its public source code](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/jsx/pages/ItemPage.jsx)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above, shown here without URL encoding.

**Keeping to this university.** All UC campuses share eScholarship. Every search is limited to this campus. A lookup succeeds only if the campus is among the item's units or their parents.

**Other sources.** The library also runs the Alexandria Digital Research Library, which holds theses since 2011. We found no confirmation that its search is open to programs.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- "Due to ongoing issues related to LLM training, eScholarship currently rate limits API access to 2 request per minute. If you require a higher rate limit, contact us." (undated; an older copy says there is no set maximum, so follow the stricter text) ([official](https://help.escholarship.org/support/solutions/articles/9000223035))
- "Please do not abuse the API with thousands of requests per hour for hours at a time." ([official](https://help.escholarship.org/support/solutions/articles/9000147730))
- API terms: "CDL may restrict or revoke your access if such action is necessary to maintain the integrity of eScholarship services." ([official](https://help.escholarship.org/support/solutions/articles/9000223036))
- Site terms: "you are welcome to use eScholarship content for text mining via our public API, so long as you respect the eScholarship API Terms of Use". ([official](https://escholarship.org/terms))
- Notice of September 15, 2026: "ongoing, unscheduled, intermittent outages" affecting the website, the API and OAI-PMH, caused by "bot swarms". The site may be taken down on purpose to contain costs, and visitors may be asked to verify they are human. No permanent fix. ([official](https://help.escholarship.org/support/solutions/articles/9000276571))
- Open metadata policy encourages use of titles, authors and dates through OAI-PMH or the API; abstracts are excluded, so do not republish them. ([official](https://help.escholarship.org/support/solutions/articles/9000210775))
- robots.txt: Disallow /search and Crawl-delay 4 for all robots. This rules out the website's own title search for a tool. /graphql and /uc/item are not disallowed. ([its public source code](https://github.com/eScholarship/jschol/blob/9f91d502c840ca0b31ad81f2635d8f0c2978b669/app/server.rb#L387))
- A third-party project's test notes say "eScholarship used to serve here but is now behind an AWS WAF CAPTCHA" (commit 328b933, 2026-10-13). They do not say which addresses are covered, so whether /graphql is one of them is unknown. ([outside source](https://github.com/sul-dlss-labs/doi-pdf/blob/328b933fd168287d4bbdfc953a1b11bcb9da9897/tests/test_browser.py#L130))
- The project's tracker says OAI-PMH is restricted during upgrades. No official text saying so was found in repeated searches, so treat OAI-PMH as off limits until the provider confirms it. ([where we looked](https://help.escholarship.org/support/solutions/articles/9000133474))

## Still open

- eScholarship offers programs no title or full-text search. Is a search by keyword enough?
- Does eScholarship count its limit per caller or for everyone together?
- Should the library's own thesis repository represent the campus instead?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
