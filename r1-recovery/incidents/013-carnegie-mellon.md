# 013 · Carnegie Mellon University

**Search and lookup worked in an earlier version.** On 24 December 2026, an earlier version of the tool searched KiltHub, found a known record, read the same record by its ID and moved on by one page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same. The present version has not run live yet. The title on the public page is not confirmed: KiltHub's website answered our program with a check for robots, so a person has to open it.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, with the condition "require official permitted API/current collection and exact source evidence" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **20 December: approved, not built.** The project's [product queue](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/institutional-finders/QUEUE.md#L21) lists KiltHub with the note "Confirm institutional Figshare scope".
- **23 December, 22:26:05 UTC: the first live check did not find the known record.** The tool had sent its words without naming a field. Figshare answered HTTP 200 with ten unrelated papers. The tool now names the field for each word.
- **24 December, 01:41:31 UTC: the website checks for robots.** We asked `kilthub.cmu.edu` for its robots.txt. It answered HTTP 202 with `x-amzn-waf-action: challenge` and no text. Our tool sends nothing there: it searches through Figshare's interface, which answers. But no program can compare the title on the public page ([receipt](../receipts/013.json)).

## Root cause

KiltHub itself was never tried before 23 December 2026. The project's existing KiltHub Finder reads OpenAlex, an index of research papers, and not KiltHub ([#127](https://github.com/Johnetordoff/osf-open/pull/127)). No record says why. The project lacked one value: Figshare's number for Carnegie Mellon, 231 ([copy of Figshare's own list, line 122](https://github.com/coldmoon1618/harvest-figshare-metadata/blob/210b6ed0b487f92e5c822b1f1ae2bf9938e53d75/output/01b_portal_list_enriched.csv?plain=1#L122)). Without it, a search returns every institution's records. The live check of 23 December failed for another reason: the tool sent its words without naming a field, and Figshare then listed ten unrelated papers. A second question is still open: whether Figshare's terms allow a search tool for other people.

Confidence: medium. Confirmed on 23 December 2026: a search with number 231 listed ten records, all on kilthub.cmu.edu ([receipt](../receipts/013.json)).

## Correction

The tool searches Carnegie Mellon's own section through Figshare's public API, the one that the project's general Figshare Finder already uses. It looks for the words in an item's main fields, such as its title and description, and names the field for each word, as [Figshare's guide](https://github.com/figshare/user_documentation/blob/4a649fd92fea9307b0bef85fad74ec01843fc6a3/swagger_documentation/index.html) asks. Without that, Figshare listed unrelated papers.

Built: `carnegie_mellon_kilthub_direct_search` and `carnegie_mellon_kilthub_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Run the live check once more, because the tool has changed since. A person then opens the public page once and compares the title. The project owner decides whether that completes the check. Before a release, settle the question about Figshare's terms: the project owner decides, or we ask Figshare support and KiltHub, kilthub@andrew.cmu.edu.

## Live check

- **23 December 2026, 22:11:39 UTC, one request.** We asked Figshare's interface for its robots.txt. It has none. HTTP 404.
- **23 December 2026, 22:26:05 UTC, no pass with an earlier version.** 1 request, last answer HTTP 200. Not shown: known record found by search, same record by lookup, second page, title on the public page. Since then the tool names a field for each word, as Figshare's guide asks.
- **23 December 2026, 22:28:13 UTC, one request.** We asked for the same words in the title, and named that field for each word. The known record was the only result. HTTP 200.
- **23 December 2026, 22:34:09 UTC, one request.** We asked for them in all main fields, again named for each word. Three records came back, the known one among them. The tool now searches this way. HTTP 200.
- **24 December 2026, 00:07:02 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 01:41:31 UTC, one request.** We asked KiltHub's website for its own robots.txt. It answered with a check for robots, so we do not open its pages. HTTP 202.
- **24 December 2026, 01:49:47 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.

Every request, with its time, address and HTTP status: [receipts/013.json](../receipts/013.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://kilthub.cmu.edu/articles/dataset/TrajAir_A_General_Aviation_Trajectory_Dataset/14866251) and compares its title with "TrajAir: A General Aviation Trajectory Dataset".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [TrajAir: A General Aviation Trajectory Dataset](https://doi.org/10.1184/R1/14866251), with the search "aviation trajectory"
- [Insider Threat Test Dataset](https://doi.org/10.1184/R1/12841247), with the search "insider threat"

## Repository and search

| | |
| --- | --- |
| Official repository | [KiltHub](https://kilthub.cmu.edu/) ([official](https://guides.library.cmu.edu/kilthub)) |
| Software | Figshare for Institutions, public API v2 ([official](https://guides.library.cmu.edu/kilthub)) |
| Search | `POST https://api.figshare.com/v2/articles/search {"search_for":":search_term: aviation AND :search_term: trajectory","institution":231,"page":1,"page_size":5}` ([official](https://github.com/figshare/user_documentation/blob/4a649fd92fea9307b0bef85fad74ec01843fc6a3/swagger_documentation/swagger_parsed.json)) |
| Exact record | `GET https://api.figshare.com/v2/articles/14866251` ([official](https://github.com/figshare/user_documentation/blob/4a649fd92fea9307b0bef85fad74ec01843fc6a3/swagger_documentation/swagger_parsed.json)) |
| Public page | `https://kilthub.cmu.edu/articles/{type}/{slug}/{id}` ([outside source](https://api.datacite.org/dois/10.1184/r1/12841247)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Figshare serves many universities. Every search carries this university's number, 231. A record counts only if its public address is on kilthub.cmu.edu.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- API rate: 'We do not have automatic rate limiting in place... We recommend that clients use the API responsibly and do not make more than one request per second. We reserve the right to throttle or block requests if we detect abuse.' ([official](https://github.com/figshare/user_documentation/blob/4a649fd92fea9307b0bef85fad74ec01843fc6a3/swagger_documentation/index.html))
- Figshare policy: public content 'can be bulk- downloaded or mined using the Figshare API, depending on the licenses the author published the content under' and needs no login. ([official](https://info.figshare.com/user-guide/figshare-policies/))
- Figshare's terms (last updated August 2025) bar automated means 'except those expressly authorized by Figshare in advance in writing'. They limit use to 'personal, non-commercial research purposes' and bar use 'in connection with any search functionality' for other people. That last wording was confirmed only in copies of the terms kept by other universities. The API guide and policy page invite API use, so the texts conflict. ([official](https://figshare.com/terms))
- KiltHub's own terms allow 'personal, non-commercial educational purposes' and forbid interfering with the service. Its policy page says 'All bibliographic metadata in KiltHub is available open access'. ([official](https://guides.library.cmu.edu/kilthub/legal))
- Web pages on figshare.com and kilthub.cmu.edu answered a plain request with HTTP 202 and an empty body in September 2026 (one developer's public notes). On 24 December 2026 KiltHub's website answered us in the same way, with a check for robots. ([outside source](https://github.com/developing-today/hardware-doc/blob/main/research/preprint-repositories/retrieval-notes.md))
- Figshare's interface, which the tool uses, has no robots.txt (HTTP 404 on 23 December 2026). ([official](https://api.figshare.com/robots.txt))

## Still open

- Do Figshare's terms allow a free tool that searches for other people? Its API guide and policy invite programs, but the terms bar automated use without written permission, and use for search tools. The same question applies to the project's general Figshare Finder, which is already public. So we took the invitation as enough for a few single requests, and leave the release to the project owner.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
