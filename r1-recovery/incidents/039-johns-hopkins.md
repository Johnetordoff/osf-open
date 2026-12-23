# 039 · Johns Hopkins University

**Built, not checked live.** The tool for Johns Hopkins Research Data Repository is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **Outside report, 19 August 2026: refused.** API Evangelist recorded HTTP 403 from `https://archive.data.jhu.edu/oai?verb=Identify` and named Cloudflare's bot check as the cause ([report](https://apis.io/providers/johns-hopkins-university/)).

## Root cause

The repository was never tried. The tracker held the university back with a general note and no reason. There may be a real obstacle, though: an outside report describes a refusal of programs on this site.

Confidence: medium. To confirm: One search, sent once, with the status and headers kept.

## Correction

The tool asks the repository's own Dataverse search. An outside report describes a refusal of programs on another address of this site, so the first live check stops at the first refusal. If that happens, ask Hopkins Data Services for permission.

Built: `johns_hopkins_research_data_direct_search` and `johns_hopkins_research_data_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [Data associated with the publication: Coordinated mosquito biting dynamics at the human skin interface](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1RMWUYT), with the search "mosquito human"
- [Dataset: Audio-visual representations of object drops](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FEP0W7Y), with the search "object drops"

## Repository and search

| | |
| --- | --- |
| Official repository | [Johns Hopkins Research Data Repository](https://archive.data.jhu.edu/) ([official](https://dataservices.library.jhu.edu/data-sharing/)) |
| Software | Dataverse, version 6.10.1 in the library's source code of October 2026 ([its public source code](https://github.com/jhu-library-devops/jh-repositories-mcp/blob/11678f59b02399d6cf135e896ff52f9b70ab9731/config/repositories/jhrdr-profile.ts)) |
| Search | `GET https://archive.data.jhu.edu/api/search?q=mosquito+human&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0&show_relevance=false&show_facets=false` ([outside source](https://dateno.io/registry/catalog/cdi00001673/)) |
| Exact record | `GET https://archive.data.jhu.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.7281%2FT1RMWUYT&excludeFiles=true&returnOwners=true` ([its public source code](https://github.com/jhu-library-devops/jh-repositories-mcp/blob/11678f59b02399d6cf135e896ff52f9b70ab9731/docs/spike/jhrdr-schema-spike.md)) |
| Public page | `https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi:{doi}` ([official](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FC304HZ)) |
| Sign-in | none by default in this software, not confirmed here |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's data. Records copied from other sites are left out. A lookup succeeds only if the dataset is published and has the DOI that was asked for.

**Other sources.** JScholarship holds the university's papers and theses. The same outside report describes a refusal there.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- Deposit policy: metadata and data 'can be found and downloaded without any restrictions. There is no user registration for data downloads'. ([official](https://dataservices.library.jhu.edu/data-sharing/deposit-policy/))
- An API directory probed /oai?verb=Identify on this host on 19 August 2026, got HTTP 403 and blames Cloudflare bot management. One outside report, not a Hopkins statement. ([outside source](https://apis.io/providers/johns-hopkins-university/))
- Hopkins library staff, 21 October 2026, about a different address: a Cloudflare-proxied library.jhu.edu hostname 'returned a challenge page (HTTP 403) to plain HTTP requests'. ([official](https://github.com/jhu-library-devops/jh-repositories-mcp/issues/53))
- No API terms, request limit or bot policy was found for this repository. Its robots.txt was not read. ([not found](https://dataservices.library.jhu.edu/data-sharing/))

## Still open

- Does the site refuse programs on its search address too?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
