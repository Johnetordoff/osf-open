# Open Scholarship Finders

Search research repositories, universities, science agencies and open data. Check and cite a record, trace U.S. funding, find retractions and reuse rights, and translate open papers. Read-only.

The plugin is a set of guides and lists for Claude. It has no scripts, server or hooks, and installs nothing else. Claude reads the public addresses in the guides with its own page reading and web search, and shows you the source of each answer.

It covers the subjects of all 344 single plugins in the [osf-open repository](https://github.com/Johnetordoff/osf-open), apart from the 7 newer Finders in `plugins/r1-direct`.

## Install

This edition is made for Anthropic's plugin directory. When the directory lists it, install it from there.

The GitHub marketplace `osf-open-plugins` does not install this edition. It installs the [edition with scripts](https://github.com/Johnetordoff/osf-open/tree/main/claude/open-scholarship-finders-scripts), which has longer lists and sends lookups from its own programs. Both have the same name, so install only one.

Start a new session after installing. Lookups need Claude's web fetch or web search turned on. Claude may ask before it opens a site. The sites are listed below. They need no account or API key.

Some apps, such as [Cowork](https://support.claude.com/en/articles/13364135-use-claude-cowork-safely), open only search results and links that you sent. There, Claude shows you the addresses it needs. Send them back in a message, and it can open them.

These tasks also work offline, with what you give Claude: planning a handover, comparing lists of organizations, checking a translation, finding a court's official source, looking up a U.S. agency or data repository, preparing a deposit package and previewing an OSF edit.

## Try it

> Find datasets about coral bleaching in Zenodo and Dryad. Show the license and DOI of each one.

> Check arXiv 1706.03762 and give me the citation in BibTeX.

> Which of the DOIs in my reference list have been retracted or corrected?

> Search the University of Cape Town's data repository for rainfall records.

> May I reuse a figure from this paper? Show me the license evidence.

> Which U.S. agencies funded this paper, and what else came from the same grant?

> Which open datasets do New York City and Boston have on air quality?

> Compare the outcomes in this OSF registration with the ones the paper reports.

## What it can do

| Skill | Use it to |
| --- | --- |
| `find-research` | Search 53 named sources, 187 U.S. research universities and hundreds of repositories. Check, cite or compare a record |
| `review-osf-study` | Search the Open Science Framework (OSF), compare a registered plan with the paper, and compare up to 50 studies |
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
| `find-grants` | Find open U.S. federal grants by topic and closing date |
| `plan-research-handover` | List the research files that need a backup or a new owner |
| `prepare-archive-deposit` | Prepare files and metadata for the Internet Archive on your computer. You upload them |
| `preview-osf-edits` | Preview a change to an OSF record. You make the change |
| `find-institute-data` | Find records from Biogen, the Broad Institute, Dana-Farber and four more institutes |
| `find-court-sources` | Find the official source for a U.S. court's opinions |
| `find-slavery-records` | Compare public records of slavery in the United States |

## Sites it contacts

Claude opens only the sites that hold the records you ask for. These 34 are the sources in the guides:

| Site | For |
| --- | --- |
| `zenodo.org` | Zenodo |
| `api.figshare.com` | Figshare records |
| `datadryad.org` | Dryad, and the datasets there by UC Berkeley authors |
| `api.datacite.org` | arXiv, Figshare searches, Mendeley Data, PANGAEA, U.S. universities, Smithsonian, USDA, the Francis Crick Institute, Janelia, and dataset checks |
| `api.openalex.org` | bioRxiv, medRxiv, PubMed Central, DANDI, PhysioNet, U.S. research, university repositories, funders, awards and papers to translate |
| `api.openaire.eu` | More repositories, most of them in Europe |
| `api.osf.io` | OSF projects, registrations and preprints |
| `api.crossref.org` | Retractions, licenses, replications, null results, related studies and funders |
| `api.github.com` | Whether a public code repository exists and has a license |
| `www.grants.gov` | U.S. federal grants, through web search |
| `archive.org` | Internet Archive |
| `dataverse.harvard.edu` | Harvard Dataverse and the Children's Hospital of Philadelphia |
| `dataverse.yale.edu` | Yale Dataverse |
| `dataverse.ucla.edu` | UCLA Dataverse |
| `prism.northwestern.edu` | Northwestern's Prism |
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

Claude also opens a paper's or record's own page, such as a doi.org link or a publisher's site, when a task needs it. `find-institute-data`, `find-slavery-records` and `find-grants` use web search and the official pages named in their guides. The court guide opens a court's site only if you ask whether it works.

## Limits

- Claude reads the answers itself. No program checks them, so open the source link before you rely on a number, date or ID.
- A page reader can shorten a long answer, and some apps refuse an address that Claude put together. Claude then asks you to send it the address, or says what it could not check.
- Grants.gov offers its search only as a form, so `find-grants` finds less than the site itself. Figshare is searched through DataCite.
- The lists in the plugin name 715 repositories. Claude looks others up by name.
- Results are public metadata. The plugin does not download datasets or prove what a paper found.
- Funding comes from what papers and award lists say. If they name no funder, the funding is unknown.
- The indexes hold part of each repository, so an empty result does not mean that nothing exists. University results include only records that name the university by its ROR ID, and many do not.
- A missing license is not permission to reuse. License evidence is not legal advice, and trial listings are not medical advice.
- Some sites limit how many lookups they accept in a day. Claude is told to stop then and say when to try again.
- It never signs in, uploads, or changes a record.
- OSF projects become read-only on [February 19, 2027](https://www.cos.io/osf-changes). If you preview a change to a project here, make it on OSF before then.

## If something does not work

| What you see | What to do |
| --- | --- |
| The site could not be reached | Turn on web fetch or web search, allow the site if Claude asks, then ask again |
| Claude cannot open an address | Send Claude the address in a message, or open it yourself and paste the answer |
| A long answer was cut off | Ask for fewer results or for one record |
| Requests are limited | Wait for the time that Claude gives, or use another source |
| A repository is not in the list | Give Claude its name or its web address |

If that does not help, [open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details. To report a security problem, follow the [security policy](https://github.com/Johnetordoff/osf-open/blob/main/SECURITY.md).

## Where the lists come from

The lists of repositories and funders were compiled in December 2026 from these sources:

- [OpenAlex](https://openalex.org/), CC0.
- P. Manghi et al., [OpenAIRE Graph v12.0.0](https://doi.org/10.5281/zenodo.23496168), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Limited to institutional and data repositories, with some names shortened.
- [Research Organization Registry (ROR) v2.17](https://doi.org/10.5281/zenodo.25205091), CC0.
- The [Open Funder Registry](https://www.crossref.org/documentation/funder-registry/), CC0, for the U.S. public agencies. Some names were made clearer.
- [re3data.org](https://www.re3data.org/), CC0, for the data repositories with a U.S. funder.
- The public lists of [Dataverse](https://dataverse.org/installations/), [DSpace](https://dspace.org/registry/) and [APIs.io](https://apis.io/), and pages of the institutions.

The MIT license covers the guides. Each source's own terms still apply to its data.

## Privacy

This is how the edition without scripts works. The [edition with scripts](https://github.com/Johnetordoff/osf-open/tree/main/claude/open-scholarship-finders-scripts#privacy) sends lookups in another way.

The plugin sends nothing by itself and has no usage measurement. Nothing goes to its author.

- **Lookups:** Claude's page reading sends your search words and record IDs to the site it opens. Web search sends the search words to the search service of the app you use. Both follow that app's settings and privacy terms.
- **Lists:** looking up a name in the plugin's own lists sends nothing to a source. The name of a repository that is not in the lists goes to OpenAlex.
- **Your text:** the guides tell Claude to keep manuscripts, translations, disclosures and handover answers in the conversation, and never to send them to a source. The conversation itself is handled by the app you use.
- **Files:** Claude saves files only when you ask, with its own file tools, where you choose: a study report, a handover plan, an archive package with copies of the files you pick, or an OSF practice draft with its edit history. The plugin does not delete them or send them anywhere.

Do not send private or unpublished material to a source. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

The repositories, universities, agencies and companies named here do not run or endorse this plugin.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
