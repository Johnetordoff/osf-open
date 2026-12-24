# 057 · Northeastern University

**Blocked: needs permission.** The library keeps out programs it has not approved. No tool was built and no request was sent.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later, with the condition "require official permitted API/current collection and exact source evidence" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **21 December, 12:49 UTC: left for later.** The tracker says that a new version of the repository is planned, "tentatively July 2027", and that the source code of Atlas "alone is not live API authorization" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)). Atlas is the library's separate interface for repository data. The code that we cite below is another program, Cerberus. Our searches did not confirm the date.

## Root cause

The library does not let in programs that it has not approved. Its robots.txt closes the whole site to them, and its filter refuses or challenges them on almost every address, including the API. We read this in the library's own public source code. We sent nothing, so we have not seen the live site's rules.

Confidence: medium. To confirm: A written answer from the library.

## Correction

Send nothing without permission. Ask the library's repository team for access for a named read-only tool, and which public collection it may search.

**Next step:** Ask the library's repository team, Library-Repository-Team@northeastern.edu, for access for a named read-only tool, and which public collection it may search.

## Live check

Not run. The library's own rules do not allow it.

Known public records:

- [Systolic array for universal matrix arithmetic](https://repository.library.northeastern.edu/files/neu:m046v333b) (`2047/D20385571 (DOI 10.17760/d20385571)`)
- [Adaptive governance on complex systems to improve system-level performance](https://repository.library.northeastern.edu/files/neu:ms40c453c) (`2047/D20808959 (DOI 10.17760/d20808959)`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Digital Repository Service (DRS)](https://repository.library.northeastern.edu/) ([official](https://repository.library.northeastern.edu/)) |
| Software | Cerberus, the library's own software, version 1.41 ([its public source code](https://github.com/NEU-Libraries/cerberus/tree/614e339255b0d8b7f6b4ab9ec31089670dccfcd6)) |
| Search | `GET https://repository.library.northeastern.edu/api/v1/search/{collection_id}?q={query}&page={page}&per_page={size}` ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/app/controllers/api/v1/search_controller.rb)) |
| Pages and total | page starts at 1. per_page is 10 by default, 100 at most (staff say their own client normally asks for 50 at most). A page past the end answers HTTP 302 pointing back to page 1, with the text "The page you've requested is more than is available." in the body, so a redirect must not be followed. Total: pagination.table.total_count, the same number as response.response.numFound. |
| Exact record | `https://repository.library.northeastern.edu/api/v1/files/{id}` ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/app/controllers/api/v1/core_files_controller.rb)) |
| Public page | `https://repository.library.northeastern.edu/files/{id}` ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/app/views/core_files/show.haml)) |
| Sign-in | none in the API, but the site's filter keeps out unknown programs |

- Built for the library's own WordPress exhibits. No public documentation was found. It searches inside one collection or set only: the code rejects a community, and the repository's top level (neu:1) is a community. Under current rules an outside Finder may not call it.
- Returns pid, breadcrumbs, thumbnails and mods; the title is mods.Title[0]. Private or unfinished items return {"error":"The item you've requested is unavailable."}; an id that matches nothing returns {"error":"An id is required for this action."}. The code sets no error status, so check for the error key. The same site filter applies.

**Keeping to this university.** The whole host belongs to Northeastern, so no shared-service filter is needed. If the library agrees, search only the collection or set it names, keep records whose active_fedora_model_ssi is CoreFile, and accept a lookup only when the returned pid equals the requested neu: id.

**Other sources.** The repository also has a harvesting feed (OAI-PMH, a way for programs to list records) at `/catalog/oai`. A directory of repositories lists it as online ([entry](https://ird.coar-repositories.org/systems/366ee795-7839-474b-90e7-f2254b8accb7?lang=en)). It has no keyword search, and robots.txt closes it. The library made an exception for the University of Cape Town, so ask about this feed too. The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-northeastern-drs/README.md). It is not counted as a pass.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- robots.txt in the source: 'User-agent: *' then 'Disallow: /'. Only Googlebot, Slurp, bingbot, Baiduspider, archive.org_bot and (since 19 Dec 2026) Claude-User are let in, and even they are refused /catalog, facet links, creator lists and /cgi. A Finder is not on that list. ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/public/robots.txt))
- Refused outright with 403 'Forbidden': client names containing 'python' or 'openai'; requests with no cookie, no referring page and `Accept: */*`; requests without browser headers from outside the United States; and requests from Google Cloud, Azure, Amazon, DigitalOcean, Oracle and many other hosting networks. Some of these rules skip clients that call themselves a bot, but robots.txt tells those same clients to stay out, so that is not permission. ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/config/initializers/zoo_rack_attack.rb))
- Challenged: any other outside client that arrives without the site's cookie gets HTTP 418 and a Cloudflare browser check, or 503 when the site is busy. /api/ is not exempt; staff note that without an exception the check would 'answer every API call with the challenge page'. Three unanswered checks, each within an hour of the last, block that address for 24 hours. ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/config/initializers/zoo_rack_attack.rb))
- Let through: campus networks, signed-in users, and named partners (among them the University of Cape Town, added 11 Aug 2025 'for OAI consumption' ([commit](https://github.com/NEU-Libraries/cerberus/commit/5fa1fc18f1acac42e07b5a84099ceceec19c7a84)), Bielefeld and KAUST). The filter also lets through pages and files of single dataset records when load is low, though robots.txt still applies. Staff can add one address by hand. ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/config/initializers/zoo_rack_attack.rb))
- The Claude-User exception covers only Anthropic's own fetcher, checked by its published addresses and capped at one request every 2 seconds. It does not cover a Finder. ([its public source code](https://github.com/NEU-Libraries/cerberus/commit/e721b606d33225ac113a8f963b47fa5020e1abdd))
- 'Advanced features include batch upload, file statistics, and access to the DRS API.' The same page gives Library-Repository-Team@northeastern.edu as the contact. So the library does offer API access, but no public terms or documentation were found. ([official](https://dsg.northeastern.edu/services/drs/))
- When the site is busy, or a client asks too often, it answers with status 503 and a page titled "Too many requests". The page says that the DRS is 'prioritizing traffic to users who are on campus, on the VPN or are logged in'. It sends anyone who thinks it is an error to 'DRS Staff' at the library's repository team. ([its public source code](https://github.com/NEU-Libraries/cerberus/blob/614e339255b0d8b7f6b4ab9ec31089670dccfcd6/public/429.html))

## Still open

- Will the library allow a named read-only tool? At what rate, and from which address?
- Which public collection should it search? The API cannot search the whole repository at once.
- Will the new version have a public API? The tracker cites the library's migration page for the date, "tentatively July 2027". Our searches did not confirm it.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
