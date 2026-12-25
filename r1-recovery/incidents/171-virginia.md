# 171 · University of Virginia

**Search and lookup worked in an earlier version.** On 24 December 2026, an earlier version of the tool searched LibraData, the university's own collection, found a known record, read the same record by its ID and moved on by one page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same. The present version has not run live yet. The title on the public page is not confirmed: the site answered our program with a check for robots, so a person has to open it. The live check of the present version waits, because a person should first read the site's rules for programs, which the site does not show to ours.

## What failed

- **18 December 2026, 18:57 UTC: one record worked.** An early tool of the project read the dataset with the DOI 10.18130/V3/LLI15D ([note](https://github.com/Johnetordoff/osf-open/pull/3#issuecomment-7850362700)).
- **20 December, by 05:19 UTC: unavailable.** The project's own direct call failed. Neither the address nor the status code was kept ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/README.md#L35)).
- **20 December, by 15:57 UTC: search and lookup worked** ([test list](https://github.com/Johnetordoff/osf-open/blob/e0250e6f2ec70fe12e21379de05788e8ed6b8892/analytics/finder_cases/local.json#L50)), and again in four live checks of the project, line `pass local-uva-libradata complete`: on 23 December at 14:19 UTC ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549)) and 23:40 UTC ([run 51465151354](https://github.com/Johnetordoff/osf-open/actions/runs/51465151354)), and on 24 December at 13:38 UTC ([run 51596163256](https://github.com/Johnetordoff/osf-open/actions/runs/51596163256)) and 16:56 UTC ([run 51629002851](https://github.com/Johnetordoff/osf-open/actions/runs/51629002851)). All four runs as a whole are marked failed because of other repositories. That test does not cover paging or the public page.
- **21 December: left for later.** The tracker listed the university in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say whether that means this university, or which hold.
- **23 December, by 15:04 UTC: not reached.** A pull request of the project says that LibraData was "unreachable from the test environment" ([#122](https://github.com/Johnetordoff/osf-open/pull/122)). It names no address and no status code. The reason may be that environment's own network: other pull requests of that afternoon could not reach DataCite, Dryad or OpenAlex either ([#121](https://github.com/Johnetordoff/osf-open/pull/121), [#125](https://github.com/Johnetordoff/osf-open/pull/125)).
- **23 December, 20:01:59 UTC: the public page checks for robots.** Search and lookup worked again. The dataset page answered HTTP 202 with the header `x-amzn-waf-action: challenge`.
- **23 December, 21:59:10 UTC: a check for robots again.** Our request for the site's robots.txt was answered the same way, HTTP 202 with the same header ([receipt](../receipts/171.json)).

## Root cause

Probably a passing fault. One record had worked on 18 December. The project's own test list records the same search and record as working on 20 December too, and both worked again on 23 December. The project's tool reports "unavailable" for several different answers, and nobody kept which one it was. A slow answer is one possible reason: one of our own searches there took 17 seconds on 23 December, and the older tool then gave up after 18. Since 24 December it waits 30. The fault does not explain why the university is still open: that tool cannot show a second page, and nobody had compared the public page.

Confidence: medium. Nobody can confirm it any more, because the status of the failed call was not kept. The same search and record have worked in every run since then that left a log.

## Correction

The tool searches LibraData, the university's own collection in its Dataverse, and leaves out the College at Wise. Its description shows the library's API terms and general terms, as the library asks of every app.

Built: `uva_libradata_direct_search` and `uva_libradata_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** A person opens https://dataverse.lib.virginia.edu/robots.txt and notes what it says about `/api`, the address that the tool uses. If it closes `/api`, put the tool on hold and ask UVA Library, libra@virginia.edu. If not, run the live check once more with the present tool, and stop if the search answers with a check for robots too. A person then opens the public page once and compares the title. The project owner decides whether that completes the check.

## Live check

- **23 December 2026, 20:01:59 UTC, no pass with an earlier version.** 4 requests, last answer HTTP 202. Not shown: title on the public page. Now it searches only LibraData and leaves out the College at Wise.
- **23 December 2026, 21:59:10 UTC, one request.** We asked the site for its robots.txt. It answered with a check for robots. HTTP 202.
- **23 December 2026, 23:01:22 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 02:51:38 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.

Every request, with its time, address and HTTP status: [receipts/171.json](../receipts/171.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FC1HNCH) and compares its title with "The University of Virginia Rotunda 3D Data".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [The University of Virginia Rotunda 3D Data](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FC1HNCH), with the search "Rotunda 3D data"
- [Antimicrobial target discovery with metabolic network models](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FXF0AVD), with the search "metabolic network models"

## Repository and search

| | |
| --- | --- |
| Official repository | [LibraData, in the University of Virginia Dataverse](https://dataverse.lib.virginia.edu/dataverse/libradata) ([official](https://library.virginia.edu/news/2026/uva-fair-and-libradata-10-years-making-data-more-open)) |
| Software | Dataverse. The library's search settings were updated for version 6.8 in February 2026. The version that runs today is not known. ([its public source code](https://github.com/uvalib/dataverse-solr-config/blob/97442926dd77a5eb105207699a59724efdd9c220/production/collection1/conf/schema.xml)) |
| Search | `GET https://dataverse.lib.virginia.edu/api/search?q=rotunda+3d+data&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0&subtree=libradata&fq=-identifierOfDataverse%3AUVAWise` ([official](https://guides.dataverse.org/en/latest/api/search.html)) |
| Exact record | `GET https://dataverse.lib.virginia.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18130%2FV3%2FC1HNCH&excludeFiles=true&returnOwners=true` ([official](https://guides.dataverse.org/en/latest/api/native-api.html)) |
| Public page | `https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi:{doi}` ([official](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi:10.18130/V3/C1HNCH)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Every search is limited to LibraData, the university's own collection. It leaves out the collection of the College at Wise, a separate college whose data sits inside LibraData. A lookup succeeds only if LibraData holds the dataset and the college's collection does not.

**Other sources.** LibraETD holds Virginia's theses. It is a separate system that shares the DOI prefix.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- API terms: you shall not 'Attempt to conceal or otherwise misrepresent your identity or your application's identity'. ([official](https://library.virginia.edu/libra/datasets/libra-data-api-terms-of-use))
- API terms: do not 'Use an unreasonable amount of bandwidth'. UVA 'reserves the right to decide what is unreasonable and may, at any time, restrict your access'. No number is given. ([official](https://library.virginia.edu/libra/datasets/libra-data-api-terms-of-use))
- Community norms: makers of third-party apps must have their users agree to the API terms and to [Libra's general terms](https://library.virginia.edu/libra/terms-of-use), show both visibly, and state that they are not affiliated with UVA. The page says that it is not a binding contract. ([official](https://library.virginia.edu/libra/datasets/libra-data-community-norms))
- We asked for this host's robots.txt on 23 December 2026. The site answered with a check for robots (HTTP 202), so we have not read it. Dataverse's sample file, which UVA Library also keeps in its public guides repository, lets crawlers read dataset pages, closes nearly everything else, including the search and record API, and asks for a 20-second delay. Whether UVA uses that sample is unknown. We used the API all the same, because the library offers it to other people's apps, under the terms above. ([usual for this software, not confirmed here](https://github.com/IQSS/dataverse/blob/897aec68f684852a720cd0fe98ae8c999f3d7cb9/doc/sphinx-guides/source/_static/util/robots.txt))
- Questions about LibraData go to libra@virginia.edu. ([official](https://library.virginia.edu/libra))

## Still open

- The project already has a direct Finder for this site, in [Finder for University Repositories](../../plugins/finder-for-university-repositories/README.md). It shows three results at most and has no second page. Ours adds pages and leaves out the College at Wise. Two more exist for Virginia. One reads DataCite, a register of DOIs, and not this site ([#127](https://github.com/Johnetordoff/osf-open/pull/127)). The other is an unreleased draft, "Finder for UVA Cultural Heritage", and reads this site (`r1-private-171` in `analytics/finder_cases/draft.json`). Which one should stay?
- Virginia's terms ask apps not to hide who they are. Our client uses a neutral name, `research-metadata-check/1.0`. Should it use the project's public name instead?
- What does this host's robots.txt say about the search? A program cannot read it.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
