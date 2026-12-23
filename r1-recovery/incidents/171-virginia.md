# 171 · University of Virginia

**Built, not checked live.** The tool for LibraData, University of Virginia Dataverse is built and passes its offline tests. The live check has not run yet.

## What failed

- **20 December 2026, by 05:19 UTC: unavailable.** The project's own direct call failed. Neither the address nor the status code was kept ([note](https://github.com/Johnetordoff/osf-open/blob/main/university/README.md)).
- **23 December, 14:19 UTC: search and lookup worked** in the project's own check of the same site, which does not test paging or the public page ([run 51354057549](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549)).

## Root cause

Probably temporary, or specific to that one call. The project's tool reports "unavailable" for several different answers, and nobody kept which one it was. Three days later, search and lookup worked on the same site.

Confidence: medium. To confirm: One complete live check that keeps the status and headers.

## Correction

The tool searches the university's own Dataverse, where LibraData lives. Its description shows the library's API terms, which the library asks of every app.

Built: `uva_libradata_direct_search` and `uva_libradata_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [The University of Virginia Rotunda 3D Data](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FC1HNCH), with the search "Rotunda 3D data"
- [Antimicrobial target discovery with metabolic network models](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FXF0AVD), with the search "metabolic network models"

## Repository and search

| | |
| --- | --- |
| Official repository | [LibraData, in the University of Virginia Dataverse](https://dataverse.lib.virginia.edu/dataverse/libradata) ([official](https://library.virginia.edu/news/2026/uva-fair-and-libradata-10-years-making-data-more-open)) |
| Software | Dataverse, version 6.8 in February 2026 ([its public source code](https://github.com/uvalib/dataverse-solr-config/blob/97442926dd77a5eb105207699a59724efdd9c220/production/collection1/conf/schema.xml)) |
| Search | `GET https://dataverse.lib.virginia.edu/api/search?q=rotunda+3d+data&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0&show_relevance=false&show_facets=false` ([official](https://guides.dataverse.org/en/latest/api/search.html)) |
| Exact record | `GET https://dataverse.lib.virginia.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18130%2FV3%2FC1HNCH&excludeFiles=true&returnOwners=true` ([official](https://guides.dataverse.org/en/latest/api/native-api.html)) |
| Public page | `https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi:{doi}` ([official](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi:10.18130/V3/C1HNCH)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only this university's data. Records copied from other sites are left out. A lookup succeeds only if the dataset is published and has the DOI that was asked for.

**Other sources.** LibraETD holds Virginia's theses. It is a separate system that shares the DOI prefix.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- API terms: you shall not 'Attempt to conceal or otherwise misrepresent your identity or your application's identity'. ([official](https://library.virginia.edu/libra/datasets/libra-data-api-terms-of-use))
- API terms: do not 'Use an unreasonable amount of bandwidth'. UVA 'reserves the right to decide what is unreasonable and may, at any time, restrict your access'. No number is given. ([official](https://library.virginia.edu/libra/datasets/libra-data-api-terms-of-use))
- API terms: makers of third-party apps must have their users agree to these terms and Libra's general terms, show them visibly, and state that they are not affiliated with UVA. ([official](https://library.virginia.edu/libra/datasets/libra-data-api-terms-of-use))
- This host's robots.txt was not read. Dataverse's sample file lets crawlers read dataset pages, closes nearly everything else, including the search and record API, and asks for a 20-second delay. ([usual for this software, not confirmed here](https://github.com/IQSS/dataverse/blob/897aec68f684852a720cd0fe98ae8c999f3d7cb9/doc/sphinx-guides/source/_static/util/robots.txt))

## Still open

- Virginia's terms ask apps not to hide who they are. Our client uses a neutral name, `research-metadata-check/1.0`. Should it use the project's public name instead?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
