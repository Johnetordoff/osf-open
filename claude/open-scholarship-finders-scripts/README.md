# Open Scholarship Finders

Search research repositories, universities, science agencies and open data. Check and cite a record, trace U.S. funding, find retractions and reuse rights, and translate open papers. Read-only.

This plugin holds the work of all 351 single plugins. If you install it, you do not need those as well.

This is the edition with scripts. The GitHub marketplace `osf-open-plugins` installs it. A [second edition without scripts](https://github.com/Johnetordoff/osf-open/tree/main/plugins/open-scholarship-finders) is prepared for Anthropic's plugin directory. It has shorter lists and looks everything up with Claude's own page reading and web search. Both have the same name, so install only one.

## Install

In the Claude app or on claude.ai:

1. Open **Customize > Plugins**.
2. Select **Add > Add marketplace > Add from a repository** and enter `Johnetordoff/osf-open`.
3. Open **Discover**, select Open Scholarship Finders and then **Add**.
4. For Claude chat and Cowork, allow the sites you want to search under Settings > Capabilities. The list is below.

Anthropic's guide to [plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude) shows these menus.

In Claude Code:

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install open-scholarship-finders@osf-open-plugins
```

Start a new session after installing. The lookups are small Python scripts. They need Python 3.10 or newer and access to the site that holds the records. No account or API key is needed.

## Try it

> Find datasets about coral bleaching in Zenodo and Dryad. Show the license and DOI of each one.

> Check arXiv 1706.03762 and give me the citation in BibTeX.

> Which of the DOIs in my reference list have been retracted or corrected?

> Search the University of Cape Town's data repository for rainfall records.

> Find UC Santa Cruz papers in eScholarship with the keyword climate change.

> May I reuse a figure from this paper? Show me the license evidence.

> Which U.S. agencies funded this paper, and what else came from the same grant?

> Which open datasets do New York City and Boston have on air quality?

> Compare the outcomes in this OSF registration with the ones the paper reports.

## What it can do

| Skill | Use it to |
| --- | --- |
| `find-research` | Search 60 named sources, 187 U.S. research universities and more than 13,000 repositories. Check, cite or compare a record |
| `review-osf-study` | Search the Open Science Framework (OSF), compare a registered plan with the paper, and make a report on up to 50 studies |
| `check-retractions` | Check DOIs for retractions, corrections and expressions of concern |
| `check-reuse-rights` | Find the license evidence for a paper, dataset or code, and draft a credit line |
| `check-data-and-code` | Check whether the data and code promised in a paper can be found |
| `find-replications` | Find possible replications and see whether they cite the original study |
| `find-null-results` | Find papers whose titles report null or negative results |
| `link-related-studies` | See which preprints, articles and registrations report the same study |
| `compare-funders-and-disclosures` | Compare a paper's funders and affiliations with public disclosures |
| `review-published-paper` | Review the methods, statistics and claims of a published paper |
| `trace-us-funding` | See who funded a paper, what an award produced and which U.S. agencies fund a topic |
| `translate-paper` | Read an open paper, translate it if its license allows that, and check the numbers in a translation |
| `find-grants` | Search open U.S. federal grants by topic and closing date |
| `plan-research-handover` | List the research files that need a backup or a new owner |
| `prepare-archive-deposit` | Prepare files and metadata for the Internet Archive. You upload them |
| `preview-osf-edits` | Preview a change to an OSF record. You make the change |
| `find-institute-data` | Find records from Biogen, the Broad Institute, Dana-Farber and four more institutes |
| `find-court-sources` | Find the official source for a U.S. court's opinions |
| `find-slavery-records` | Compare public records of slavery in the United States |

The plan comparison and the report come from [Study Ledger](https://study-ledger-research.pages.dev/), which is also an app of its own.

## Sites it contacts

The scripts send a request only to the site that holds the records you ask for.

| Site | For |
| --- | --- |
| `zenodo.org` | Zenodo |
| `api.figshare.com` | Figshare |
| `datadryad.org` | Dryad, and the datasets there by UC Berkeley authors |
| `api.datacite.org` | arXiv, Mendeley Data, PANGAEA, U.S. universities, Smithsonian, USDA, the Francis Crick Institute, Janelia, and dataset checks |
| `api.openalex.org` | bioRxiv, medRxiv, PubMed Central, DANDI, PhysioNet, U.S. research, thousands of university repositories, funders, awards and papers to translate |
| `api.openaire.eu` | Thousands more repositories, most of them in Europe |
| `api.osf.io` | OSF projects, registrations and preprints |
| `api.crossref.org` | Retractions, licenses, replications, null results, related studies and funders |
| `api.github.com` | Whether a public code repository exists and has a license |
| `api.grants.gov` | U.S. federal grants |
| `archive.org` | Internet Archive |
| `dataverse.harvard.edu` | Harvard Dataverse and the Children's Hospital of Philadelphia |
| `dataverse.yale.edu` | Yale Dataverse |
| `dataverse.ucla.edu` | UCLA Dataverse |
| `prism.northwestern.edu` | Northwestern's Prism |
| `escholarship.org` | Articles and theses from UC Berkeley, UC San Francisco, UC Santa Barbara and UC Santa Cruz |
| `utdallas.alma.exlibrisgroup.com` | Theses in UT Dallas's library catalog |
| `tulane.alma.exlibrisgroup.com` | Theses in Tulane University's library catalog |
| `api.mdsoar.org` | ScholarWorks@UMBC |
| `cmr.earthdata.nasa.gov` | NASA Earthdata |
| `www.sciencebase.gov` | USGS ScienceBase |
| `www.osti.gov` | Department of Energy reports |
| `data.epa.gov` | EPA Toxics Release Inventory |
| `api.tidesandcurrents.noaa.gov` | NOAA water level stations |
| `gis.blm.gov` | Bureau of Land Management maps |
| `api.bls.gov` | Bureau of Labor Statistics |
| `clinicaltrials.gov` | GSK and Regeneron trials |
| `eutils.ncbi.nlm.nih.gov` | Wistar datasets in GEO |
| `www.ebi.ac.uk` | Articles by Monell authors and about Project GENIE |
| `pmc-oa-opendata.s3.amazonaws.com` | Full text of open articles, from the National Library of Medicine's PMC Article Datasets |
| `www.cbioportal.org` | Memorial Sloan Kettering studies |
| `api.us.socrata.com` | Open data of New York City, New York State, New Jersey, Connecticut, Delaware and Cambridge, Massachusetts |
| `data.boston.gov` | Analyze Boston |
| `gis.data.mass.gov` | MassGIS |
| `opendataphilly.org` | OpenDataPhilly |
| `arcgis.dvrpc.org` | Traffic counts in the Philadelphia region |
| `api.gbif.org` | Specimens at Harvard, the New York Botanical Garden and the Academy of Natural Sciences |
| `gnomad.broadinstitute.org` | gnomAD genes |

`find-institute-data` and `find-slavery-records` have no script. Claude uses its own web search there.

## Limits

- Results are public metadata. The plugin does not download datasets or prove what a paper found.
- Funding comes from what papers and award lists say. If they name no funder, the funding is unknown.
- The indexes hold part of each repository, so an empty result does not mean that nothing exists. University results include only records that name the university by its ROR ID, and many do not.
- A missing license is not permission to reuse. License evidence is not legal advice, and trial listings are not medical advice.
- Some sites limit how many lookups they accept in a day. The plugin then stops and says when to try again.
- eScholarship takes two requests a minute, counted for its four campuses together. Its search looks only at an item's own keywords, and some items have none.
- The library catalogs of UT Dallas and Tulane get one request every ten seconds.
- If eScholarship, one of these two catalogs or ScholarWorks@UMBC refuses a request, the plugin does not ask that site again for at least an hour.
- It never signs in, uploads, or changes a record.
- OSF projects become read-only on [February 19, 2027](https://www.cos.io/osf-changes). If you preview a change to a project here, make it on OSF before then.

## If something does not work

| What you see | What to do |
| --- | --- |
| The site could not be reached | In Claude chat or Cowork, allow that site under Settings > Capabilities, then ask again |
| Python 3.10 or newer is needed | Update Python on your computer |
| Requests are limited | Wait for the time that Claude gives, or use another source |
| A source key is not known | Ask Claude to look up the repository by the name of its university |

If that does not help, [open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details. To report a security problem, follow the [security policy](https://github.com/Johnetordoff/osf-open/blob/main/SECURITY.md).

## Where the lists come from

The lists of repositories and funders were compiled in December 2026 from these sources:

- [OpenAlex](https://openalex.org/), CC0.
- P. Manghi et al., [OpenAIRE Graph v12.0.0](https://doi.org/10.5281/zenodo.23496168), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Limited to institutional and data repositories, with some names shortened.
- [Research Organization Registry (ROR) v2.17](https://doi.org/10.5281/zenodo.25205091), CC0.
- The [Open Funder Registry](https://www.crossref.org/documentation/funder-registry/), CC0, for the U.S. public agencies. Some names were made clearer.
- [re3data.org](https://www.re3data.org/), CC0, for the data repositories with a U.S. funder.
- The public lists of [Dataverse](https://dataverse.org/installations/), [DSpace](https://dspace.org/registry/) and [APIs.io](https://apis.io/), and pages of the institutions.

The MIT license covers the code. Each source's own terms still apply to its data.

## Privacy

In this edition, scripts send your search words and record IDs straight to the site you search. `find-institute-data` and `find-slavery-records` have no scripts, and `translate-paper` can look for a paper without one. There Claude's own web search and page reading send the words to the search service of your app and to the pages it opens. The full lists of repositories are in the plugin, so looking up a name in them sends nothing. The scripts send nothing to the plugin's author. They save files only when you ask, and only on the computer where Claude runs them: a study report, an archive package with copies of the files you choose, or an OSF practice draft with its edit history. The plugin does not delete them or send them anywhere. One small file is saved without asking, in your cache folder. It holds the names of a few university sites and the times of requests to them, so that their limits also hold in the next lookup. It holds no search words. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

The repositories, universities, agencies and companies named here do not run or endorse this plugin.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
