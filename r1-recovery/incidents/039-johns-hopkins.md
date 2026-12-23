# 039 · Johns Hopkins University

**Built, not checked live.** The tool for Johns Hopkins Research Data Repository is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later, with the condition "resolve known source holds first" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say which hold it means for this university.
- **Outside report, 19 August 2026: refused.** API Evangelist recorded HTTP 403 from `https://archive.data.jhu.edu/oai?verb=Identify` and named Cloudflare's bot check as the cause ([report](https://apis.io/providers/johns-hopkins-university/)).

## Root cause

The repository was never tried. The tracker held the university back with a general note and no reason. There may be a real obstacle, though: an outside report describes a refusal of programs on this site.

Confidence: medium. To confirm: One search, sent once, with the status and headers kept.

## Correction

The tool asks the repository's own Dataverse search. An outside report describes a refusal of programs on another address of this site, so the first live check stops at the first refusal.

Built: `johns_hopkins_research_data_direct_search` and `johns_hopkins_research_data_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Read https://archive.data.jhu.edu/robots.txt. If it leaves the search open, run one live check. If either says no, stop and ask Hopkins Data Services, dataservices@jhu.edu.

## Live check

Not run. Nothing was sent to this site yet.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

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

**Keeping to this university.** This site holds only this university's data. Records copied from other sites are left out, and every DOI must carry one of the repository's three prefixes: `10.7281`, `10.34976` or `10.48732`. A lookup succeeds only if the dataset is published and has the DOI that was asked for.

**Other sources.** JScholarship holds the university's papers and theses. The same outside report describes a refusal there. The library is also building [an MCP server of its own](https://github.com/jhu-library-devops/jh-repositories-mcp) for its repositories. We found no public address for it yet.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- Deposit policy: metadata and data 'can be found and downloaded without any restrictions. There is no user registration for data downloads'. ([official](https://dataservices.library.jhu.edu/data-sharing/deposit-policy/))
- An API directory probed /oai?verb=Identify on this host on 19 August 2026, got HTTP 403 and blames Cloudflare bot management. One outside report, not a Hopkins statement. ([outside source](https://apis.io/providers/johns-hopkins-university/))
- Hopkins library staff, 21 October 2026, about a different address: a Cloudflare-proxied library.jhu.edu hostname 'returned a challenge page (HTTP 403) to plain HTTP requests'. ([official](https://github.com/jhu-library-devops/jh-repositories-mcp/issues/53))
- No API terms, request limit or bot policy was found for this repository. Its robots.txt was not read. Dataverse's sample file opens dataset pages, closes nearly everything else, including the search and record API, and asks for a 20-second delay; whether Hopkins uses it is unknown. ([usual for this software, not confirmed here](https://github.com/IQSS/dataverse/blob/897aec68f684852a720cd0fe98ae8c999f3d7cb9/doc/sphinx-guides/source/_static/util/robots.txt))

## Still open

- Does the site refuse programs on its search address too?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
