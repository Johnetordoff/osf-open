# 039 · Johns Hopkins University

**On hold: human check.** The tool for the Johns Hopkins Research Data Repository is built and passes its offline tests. On 23 December 2026 the site answered its first live search with HTTP 403 and a check for robots, and we stopped. The tool is switched off until Hopkins Data Services agrees.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say whether that means this university, or which hold.
- **20 December: approved, not built.** The project's [product queue](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/institutional-finders/QUEUE.md#L12) lists this repository with the note "Confirm current public API and DOI scope".
- **Outside report, 19 August 2026: refused.** API Evangelist recorded HTTP 403 from `https://archive.data.jhu.edu/oai?verb=Identify` and named Cloudflare's bot check as the cause ([report](https://apis.io/providers/johns-hopkins-university/)).
- **23 December, 23:02:01 UTC: refused.** The first search of our live check answered HTTP 403. The answer came from Cloudflare, a service in front of the site, with the header `cf-mitigated: challenge`, the sign of a check for robots. We stopped there ([receipt](../receipts/039.json)).

## Root cause

Cloudflare, a service in front of the site, checks for robots on the search address, although the site's robots.txt leaves it open. A program cannot pass that check, and it must not try. This showed only on 23 December 2026, because nobody had tried the repository before. The project's existing Finder reads DataCite, a register of DOIs, and not this site ([#127](https://github.com/Johnetordoff/osf-open/pull/127)). The tracker held the university back with a general note and no reason.

Confidence: high. Confirmed on 23 December 2026: our first search got that check.

## Correction

The tool asks the repository's own Dataverse search. The site's robots.txt leaves that address open, but Cloudflare, a service in front of the site, checks for robots there. A tool must not try to pass that check. So Hopkins Data Services has to let the tool in. The other way would be the library's own search server for AI tools, once it is public.

Built: `johns_hopkins_research_data_direct_search` and `johns_hopkins_research_data_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Hopkins Data Services, dataservices@jhu.edu, whether a small read-only tool may use the search, and when the library's own search server will be public. When they agree and the project owner lifts the hold, run one live check.

## Live check

- **23 December 2026, 22:01:11 UTC, one request.** We asked the site for its robots.txt. It leaves every address open to programs in general, names training crawlers that must stay out, and asks for no delay. HTTP 200.
- **23 December 2026, 23:02:01 UTC, no pass with an earlier version.** 1 request, last answer HTTP 403. Not shown: known record found by search, same record by lookup, second page, title on the public page.

Every request, with its time, address and HTTP status: [receipts/039.json](../receipts/039.json). The text of the answers is not kept there.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Data associated with the publication: Coordinated mosquito biting dynamics at the human skin interface](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1RMWUYT), with the search "mosquito human"
- [Dataset: Audio-visual representations of object drops](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FEP0W7Y), with the search "object drops"

## Repository and search

| | |
| --- | --- |
| Official repository | [Johns Hopkins Research Data Repository](https://archive.data.jhu.edu/) ([official](https://dataservices.library.jhu.edu/data-sharing/)) |
| Software | Dataverse, version 6.10.1 in the library's source code of October 2026 ([its public source code](https://github.com/jhu-library-devops/jh-repositories-mcp/blob/11678f59b02399d6cf135e896ff52f9b70ab9731/config/repositories/jhrdr-profile.ts)) |
| Search | `GET https://archive.data.jhu.edu/api/search?q=mosquito+human&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0` ([outside source](https://dateno.io/registry/catalog/cdi00001673/)) |
| Exact record | `GET https://archive.data.jhu.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.7281%2FT1RMWUYT&excludeFiles=true&returnOwners=true` ([its public source code](https://github.com/jhu-library-devops/jh-repositories-mcp/blob/11678f59b02399d6cf135e896ff52f9b70ab9731/docs/spike/jhrdr-schema-spike.md)) |
| Public page | `https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi:{doi}` ([official](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FC304HZ)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's data. Records copied from other sites are left out, and every DOI must carry one of the repository's three prefixes: `10.7281`, `10.34976` or `10.48732`. A lookup succeeds only if the dataset is published and has the DOI that was asked for.

**Other sources.** JScholarship holds the university's papers and theses. The outside report named above describes a refusal there too. The library is also building its own read-only search server for AI tools ([source code](https://github.com/jhu-library-devops/jh-repositories-mcp)). It covers both repositories. Its notes name a test address but no public release.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- The site's robots.txt, read on 23 December 2026, leaves every address open to programs in general and asks for no delay. It closes the whole site to named training crawlers, ClaudeBot and GPTBot among them. It also sets `search=yes, ai-train=no, use=reference`: search results with links and short excerpts are welcome, training is not. AI-generated search summaries do not count as search there. About putting content into an AI model to answer a question (`ai-input`) the file sets nothing. By its own words it then neither grants nor restricts that. An AI app does this with the tool's results, so ask about it too. ([official](https://archive.data.jhu.edu/robots.txt))
- Deposit policy: metadata and data 'can be found and downloaded without any restrictions. There is no user registration for data downloads'. ([official](https://dataservices.library.jhu.edu/data-sharing/deposit-policy/))
- An API directory probed /oai?verb=Identify on this host on 19 August 2026, got HTTP 403 and blames Cloudflare bot management. One outside report, not a Hopkins statement. ([outside source](https://apis.io/providers/johns-hopkins-university/))
- Hopkins library staff, 21 October 2026, about a different address: a Cloudflare-proxied library.jhu.edu hostname 'returned a challenge page (HTTP 403) to plain HTTP requests'. ([official](https://github.com/jhu-library-devops/jh-repositories-mcp/issues/53))
- No API terms or request limit was found for this repository. The only rules for programs that we found are in its robots.txt, above. ([where we looked](https://archive.data.jhu.edu))

## Still open

- Does Cloudflare check every program here, or only those from shared internet addresses such as ours?
- When will the library's own search server be public, and may the project point to it?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
