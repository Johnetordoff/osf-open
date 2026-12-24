# 071 · Rutgers University-New Brunswick

**On hold: closed to programs.** The tool for the theses in RUcore is built and passes its offline tests. The site's robots.txt asks all programs to stay out of `/api/search/`, the address that the tool uses, so it is switched off until Rutgers University Libraries agree.

## What failed

- **No request to this repository was on record before 23 December 2026.** The project's released Finder covers one record on another site, the citation for a herbarium's bryophyte collection ([record](https://github.com/Johnetordoff/osf-open/blob/f599dde28c3eddd0ffa21db064c29e75ac139acc/mcp-registry/r1/rutgers01/qualified.json), [release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a)).
- **23 December, 22:00:54 UTC: closed to programs.** The site's robots.txt closes `/api/search/` to all programs, the address that our tool uses. Four of our five requests earlier that day had gone there, before we read the file ([receipt](../receipts/071.json)).

## Root cause

The repository was never tried before 23 December 2026. The released Finder covers a herbarium dataset on another site. RUcore has its own documented services for search and records, and they answered our first requests. The library's page offers them to other programs, but the site's robots.txt closes the search address to all programs. The two do not fit together, so we ask first.

Confidence: high. To confirm: Rutgers University Libraries say whether the tool may use the search service.

## Correction

The tool searches RUcore directly and keeps the theses of New Brunswick schools. The herbarium citation stays as it is, as a separate and narrow source.

Built: `rutgers_rucore_search` and `rutgers_rucore_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Rutgers University Libraries, rucore@libraries.rutgers.edu, whether a small read-only tool that people use from AI apps may use `/api/search/`. The site's robots.txt closes that address to all programs, and the whole site to many AI programs, although the library's own page offers the service to programs. When they agree and the project owner lifts the hold, run one live check: no second page has been read yet. The owner also says whether theses alone count.

## Live check

- **23 December 2026, 19:59:06 UTC, one request.** We read the official page that documents the search methods. HTTP 200.
- **23 December 2026, 19:59:23 UTC, one request.** We asked the theses portal for its search fields and collections. It named 14 collections. HTTP 200.
- **23 December 2026, 19:59:29 UTC, one request.** We searched for "evolving modern storage stack". The known thesis was the only result. HTTP 200.
- **23 December 2026, 19:59:49 UTC, one request.** We looked up one New Brunswick thesis and one Newark thesis. Each record names its collection. HTTP 200.
- **23 December 2026, 20:21:39 UTC, one request.** We tried to limit one search to the two New Brunswick graduate schools. No results, so the tool checks the collection of each record itself. HTTP 200.
- **23 December 2026, 22:00:54 UTC, one request.** We asked the site for its robots.txt. It closes `/api/search/` to all programs. HTTP 200.

Every request, with its time, address and HTTP status: [receipts/071.json](../receipts/071.json). The text of the answers is not kept there. These requests did not use the tool. They did not read a second page or a public page. The check of the tool has not run.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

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

**Keeping to this university.** The site searches the theses of every Rutgers campus together. The tool keeps those whose collection belongs to a New Brunswick school: Graduate Studies, the former Graduate School-New Brunswick, Education, Applied and Professional Psychology, Mason Gross, Social Work and Bloustein. The Newark and Camden collections are left out, and a lookup refuses their theses. Theses from biomedical programs in Newark can still appear, because they are in the School of Graduate Studies collection. The total still counts every campus, and the tool says so.

**Other sources.** SOAR holds faculty articles. Its feed has no keyword search. SOAR lists New Brunswick as a unit of its own, but we did not find the code that the feed uses for it.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- The site's robots.txt closes `/search/`, `/api/search/`, `/api/relationship/`, `/api/oai-pmh/` and a few other addresses to all programs, and the whole site to a long list of AI programs. We read it on 23 December 2026 at 22:00 UTC, after our five requests to `/api/`. ([official](https://rucore.libraries.rutgers.edu/robots.txt))
- The services are offered to outside programs: "RUcore has been developing web services that allow software applications to easily interact with our repository framework of services." The key is a "Portal key used to provide access to the API, system generated when portal is created." No sign-in or registration was seen for search; some methods of the permanent-address (PURL) service do need an authorization key. ([official](https://rucore.libraries.rutgers.edu/api/?api=search))
- A bot check protects part of the site. Version notes say "Implementing Cloudflare Turnstile" (9.1, Discovery & Access/Partner Portal), with fixes in 9.3.1 and 9.3.10. They do not say whether it covers /api/. Five requests to /api/ on 23 December 2026 met no check. If one comes back, stop and record it. ([official](https://rucore.libraries.rutgers.edu/about/version.php))
- Public notes from 2026 differ. One log got HTTP 200 for a thesis file on 19 September. [Another](https://github.com/CenterCoopMedia/njblackpress/blob/38863968bb875319f4d1030e26b2bac8a51564f1/data/research/depth-hunt/batches/batch-1.json) says that a portal search page sent empty answers to direct requests on 19 August. Neither tested /api/. ([outside source](https://github.com/mysticflounder/lean-formalizations/blob/db02244c25aecd74eb96d9186c922387824c1258/docs/near-enemy-prior-art-2026-09-19/citations.md))
- API terms and rate limits were not found. ([where we looked](https://rucore.libraries.rutgers.edu/))

## Still open

- Which counts: the library's page, which offers the search service to other programs, or robots.txt, which closes it?
- The School of Graduate Studies also runs some biomedical programs in Newark. Should their theses count for New Brunswick? The tool shows them, because their collection does not separate them.
- Should the theses of the health schools count too: Health Professions (215), Nursing (927) and Public Health (28)? They belong to Rutgers Health and are left out for now. Two old collections, Queens College (2 theses) and Rutgers College (7 theses), are left out too.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
