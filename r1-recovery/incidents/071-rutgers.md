# 071 · Rutgers University-New Brunswick

**Built, not checked live.** The tool for the theses in RUcore is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository was on record before 23 December 2026.** The project's released Finder covers one record on another site, the citation for a herbarium's bryophyte collection ([record](https://github.com/Johnetordoff/osf-open/blob/f599dde28c3eddd0ffa21db064c29e75ac139acc/mcp-registry/r1/rutgers01/qualified.json), [release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a)).

## Root cause

The repository was never tried before 23 December 2026. The released Finder covers a herbarium dataset on another site. RUcore has its own documented services for search and records, and they answered on the first try, so nothing technical stood in the way.

Confidence: high. To confirm: One complete live check.

## Correction

The tool searches RUcore directly and keeps the theses of New Brunswick schools. The herbarium citation stays as it is, as a separate and narrow source.

Built: `rutgers_rucore_search` and `rutgers_rucore_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

- **23 December 2026, 19:59:06 UTC, one look.** Read the official page that documents the search methods. HTTP 200.
- **23 December 2026, 19:59:23 UTC, one look.** Ask the theses portal for its search fields and collections. HTTP 200.
- **23 December 2026, 19:59:29 UTC, one look.** See what a search answer looks like. HTTP 200.
- **23 December 2026, 19:59:49 UTC, one look.** See how a lookup names the campus: one New Brunswick thesis and one Newark thesis. HTTP 200.
- **23 December 2026, 20:21:39 UTC, one look.** See whether one search can be limited to the two New Brunswick graduate schools. HTTP 200.

Every request and answer: [receipts/071.json](../receipts/071.json).

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Evolving modern storage stack: I/O abstraction, caching, and prefetching](https://rucore.libraries.rutgers.edu/rutgers-lib/74700/), with the search "storage caching"
- [Controlling long-horizon behavior in reinforcement learning](https://rucore.libraries.rutgers.edu/rutgers-lib/74366/), with the search "controlling long-horizon behavior"

## Repository and search

| | |
| --- | --- |
| Official repository | [RUcore, the Rutgers University Community Repository](https://rucore.libraries.rutgers.edu/) ([official](https://www.libraries.rutgers.edu/research-support/open-access-scholarship/rucore-institutional-repository)) |
| Software | RUcore 9.4.6, the library's own software ([official](https://rucore.libraries.rutgers.edu/about/version.php)) |
| Search | `GET https://rucore.libraries.rutgers.edu/api/search/query/?key=ETD-RU&q1=storage+caching&q1field=object&orderby=relevance&numresults=10&start=1&output=json` ([official](https://rucore.libraries.rutgers.edu/api/?api=search)) |
| Exact record | `GET https://rucore.libraries.rutgers.edu/api/search/record/?key=ETD-RU&id%5B%5D=rutgers-lib%3A74700&output=json` ([official](https://rucore.libraries.rutgers.edu/api/?api=search)) |
| Public page | `https://rucore.libraries.rutgers.edu/rutgers-lib/{id}/` ([official](https://rucore.libraries.rutgers.edu/rutgers-lib/74366/)) |
| Sign-in | none. The `key` in the address is a public code, not a secret. |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** The site searches the theses of every Rutgers campus together. The tool keeps those whose collection belongs to a New Brunswick school: Graduate Studies, the former Graduate School-New Brunswick, Education, Applied and Professional Psychology, Mason Gross, Social Work and Bloustein. Theses from Newark and Camden are left out, and a lookup refuses them. The total still counts every campus, and the tool says so.

**Other sources.** SOAR holds faculty articles. Its feed has no keyword search, and we found no mark for the New Brunswick campus.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- The services are offered to outside programs: "RUcore has been developing web services that allow software applications to easily interact with our repository framework of services." The key is a "Portal key used to provide access to the API, system generated when portal is created." No sign-in or registration was seen for search; some methods of the permanent-address (PURL) service do need an authorization key. ([official](https://rucore.libraries.rutgers.edu/api/?api=search))
- A bot check protects part of the site. Version notes say "Implementing Cloudflare Turnstile" (9.1, Discovery & Access/Partner Portal), with fixes in 9.3.1 and 9.3.10. They do not say whether it covers /api/. Five requests to /api/ on 23 December 2026 met no check. If one comes back, stop and record it. ([official](https://rucore.libraries.rutgers.edu/about/version.php))
- Public notes from 2026 differ. One log got HTTP 200 for a thesis file on 19 September. [Another](https://github.com/CenterCoopMedia/njblackpress/blob/38863968bb875319f4d1030e26b2bac8a51564f1/data/research/depth-hunt/batches/batch-1.json) says that a portal search page sent empty answers to direct requests on 19 August. Neither tested /api/. ([outside source](https://github.com/mysticflounder/lean-formalizations/blob/db02244c25aecd74eb96d9186c922387824c1258/docs/near-enemy-prior-art-2026-09-19/citations.md))
- The robots file, API terms and rate limits were not found. ([where we looked](https://rucore.libraries.rutgers.edu/))

## Still open

- What does the site's robots.txt say about the search service?
- The School of Graduate Studies also runs some biomedical programs in Newark. Should their theses count for New Brunswick? The tool shows them, because their collection does not separate them.
- Should the theses of the health schools count too: Health Professions (215), Nursing (927) and Public Health (28)? They belong to Rutgers Health and are left out for now.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
