# 071 · Rutgers University-New Brunswick

**Not built yet: needs one live look.** RUcore, the Rutgers repository, has its own documented search service, which the project never tried. A record's campus is part of the check, and only a real answer shows where a record names it.

## What failed

- **No request to this repository is on record.** The released Finder covers one record on another site, the citation for a herbarium's bryophyte collection ([release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a)).

## Root cause

The repository was never tried. The released Finder covers a herbarium dataset on another site. RUcore has its own documented services for search, records and harvesting.

Confidence: high. To confirm: One search for the known thesis that returns it.

## Correction

Search RUcore directly. Keep a record only if it belongs to one of the two New Brunswick thesis collections. Theses from Newark and Camden sit in the same service and must be refused. The herbarium citation stays as it is, as a separate and narrow source.

**Next step:** One search and one record from RUcore, then the tool, then the live check.

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records:

- [Evolving modern storage stack: I/O abstraction, caching, and prefetching](https://rucore.libraries.rutgers.edu/rutgers-lib/74700/) (`10.7282/t3-84ce-qf81`)
- [Controlling long-horizon behavior in reinforcement learning](https://rucore.libraries.rutgers.edu/rutgers-lib/74366/) (`10.7282/t3-vnay-cv52`)

## Repository and search

| | |
| --- | --- |
| Official repository | [RUcore, the Rutgers University Community Repository](https://rucore.libraries.rutgers.edu/) ([official](https://www.libraries.rutgers.edu/research-support/open-access-scholarship/rucore-institutional-repository)) |
| Software | RUcore 9.4.5, the library's own software ([official](https://rucore.libraries.rutgers.edu/about/version.php)) |
| Search | `GET https://rucore.libraries.rutgers.edu/api/search/query/?key=ETD-RU&q1={query}&q1field=fulltext&numresults={size}&start={start}` ([official](https://rucore.libraries.rutgers.edu/api/?api=search)) |
| Pages and total | numresults sets the rows per page. start is the first row, counted from 1, so start = (page - 1) x size + 1. Total: total attribute of the <results> element; each <result> has resultposition and recordid. |
| Exact record | `https://rucore.libraries.rutgers.edu/api/search/record/?key=root&id[]=rutgers-lib:{id}` ([official](https://rucore.libraries.rutgers.edu/api/?api=search)) |
| Public page | `https://rucore.libraries.rutgers.edu/rutgers-lib/{id}/` ([official](https://rucore.libraries.rutgers.edu/rutgers-lib/74366/)) |
| Sign-in | none. The `key` in the address is a public code, not a secret. |

- The official page lists four methods: Facets, Form, Record and Query. We could not see the Query parameter table. These parameter names come from RUcore's own portal links and from a public script that calls /api/search/query/. ETD-RU, the theses portal key, comes from a 2022 public script. First send one documented Form request, /api/search/form/?key=ETD-RU. It lists the accepted field names and the collections. If ETD-RU is not known there, use root, the key in RUcore's own examples.
- id[] is required and is a list: "you can provide multiple identifiers in a single request". So one request can check a whole page of hits. A second documented route is OAI-PMH GetRecord at https://rucore.libraries.rutgers.edu/api/oai-pmh/ with identifier oai:example.org:rutgers-lib:{id}. That odd prefix is real: OpenAlex holds oai:example.org:rutgers-lib:77034, dated 17 December 2026.

**Keeping to this university.** Keep a record, from search or lookup, only if its Collection is "School of Graduate Studies Electronic Theses and Dissertations" or "Graduate School - New Brunswick Electronic Theses and Dissertations". Reject the "Graduate School - Newark" and "Camden Graduate School" thesis collections. "Rutgers University" alone proves nothing, because every campus uses it. Two records must be rejected: rutgers-lib:72893 (Newark) and rutgers-lib:76468 (Camden). The School of Graduate Studies also covers some health programs, a few of them in Newark.

**Other sources.** SOAR holds faculty articles. Its feed has no keyword search, and we found no mark for the New Brunswick campus.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- The services are offered for outside programs: "These web services are REST based and typically respond to requests in XML or JSON." A mailing list announces outages. We saw no sign-in or registration for search; some methods of the permanent-address (PURL) service do need an authorization key. ([official](https://rucore.libraries.rutgers.edu/api/))
- A bot check protects part of the site. Version notes say "Implementing Cloudflare Turnstile" (9.1, Discovery & Access/Partner Portal), with fixes in 9.3.1 and 9.3.10. They do not say whether it covers /api/. If a challenge comes back, stop and record it. ([official](https://rucore.libraries.rutgers.edu/about/version.php))
- Public notes from 2026 differ. One log got HTTP 200 for a thesis file on 19 September. Another says a portal search page sent empty answers to direct requests on 19 August. Neither tested /api/. ([outside source](https://github.com/mysticflounder/lean-formalizations/blob/db02244c25aecd74eb96d9186c922387824c1258/docs/near-enemy-prior-art-2026-09-19/citations.md))
- The robots file, API terms and rate limits were not found. ([not found](https://rucore.libraries.rutgers.edu/))

## Still open

- Where does a record name its campus collection?
- Does the human check on part of the site also cover the search service?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
