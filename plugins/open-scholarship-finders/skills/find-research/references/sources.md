# Addresses for each source

Read these addresses with your own page reading. Each one is a public GET address that returns JSON, unless the text says otherwise. Replace the words in capitals:

- `WORDS`: the search words, joined with `+`, such as `coral+bleaching`. `WORD1` and `WORD2` are single words. Leave out the part for a word you do not have, or repeat it for more words.
- `ID`: the ID in the form that the row gives. Write `/` in a DOI as `%2F` where the address shows `doi%3A` before it.
- Other capitals: the value in the column with that heading.

`5` is the number of results. Use up to 10. For the next page, raise `page` by 1, or raise `start`, `offset` or `retstart` by the number of results.

## DataCite

Search: `https://api.datacite.org/dois?client-id=CLIENT&prefix=PREFIX&query=WORDS&page%5Bnumber%5D=1&page%5Bsize%5D=5&disable-facets=true&fields%5Bdois%5D=doi,titles,creators,publisher,publicationYear,version,rightsList`

Record: `https://api.datacite.org/dois/ID`

| Source | CLIENT | PREFIX | ID |
| --- | --- | --- | --- |
| `arxiv` | arxiv.content | 10.48550 | `10.48550/arxiv.` and the arXiv number without its version |
| `mendeley-data` | bl.mendeley | 10.17632 | DOI |
| `pangaea` | pangaea.repository | 10.1594 | DOI. Search with a phrase from the title: write `query=titles.title%3A%22WORDS%22` |

Check that the record's own client or DOI prefix belongs to the source. The DOI of an arXiv paper stands for all its versions.

## DataCite by DOI prefix

Search: `https://api.datacite.org/dois?prefix=PREFIX&query=WORDS&page%5Bsize%5D=5&page%5Bnumber%5D=1&disable-facets=true`

Record: `https://api.datacite.org/dois/ID`

| Source | PREFIX | ID |
| --- | --- | --- |
| `smithsonian` | 10.25573 | DOI |
| `usda` | 10.15482 | DOI |
| `crick` | 10.25418 | DOI |
| `janelia` | 10.25378 | DOI |

## DataCite by university

Search: `https://api.datacite.org/dois?query=WORDS&affiliation-id=ROR&affiliation=true&page%5Bnumber%5D=1&page%5Bsize%5D=5&disable-facets=true&fields%5Bdois%5D=doi,titles,creators,publisher,publicationYear,version,rightsList,contributors,types`

Record: `https://api.datacite.org/dois/ID?affiliation=true`

`ROR` is the ID of the university in `data/universities.json`. Some universities have several. Search each one. Count a record only if a creator or contributor has that ROR ID.

## Zenodo

Search: `https://zenodo.org/api/records?q=WORDS&size=5&page=1&sort=bestmatch&all_versions=false`

Record: `https://zenodo.org/api/records/ID`

| Source | ID |
| --- | --- |
| `zenodo` | Record number, at the end of the DOI |

Use `sort=mostrecent` for the newest records and `all_versions=true` for every version. Each version has its own DOI, so say which one you cite.

## Figshare

Record: `https://api.figshare.com/v2/articles/ID`

| Source | ID |
| --- | --- |
| `figshare` | Article number, after `figshare.` in the DOI |

Figshare's own search takes a form post, which page reading cannot send. Search its DOIs at DataCite instead: use the search under "DataCite by DOI prefix" with the prefix `10.6084`. It leaves out records that institutions keep under their own prefix. Then open the record here.

## Dryad

Search: `https://datadryad.org/api/v2/search?q=WORDS&per_page=5&page=1`

Record: `https://datadryad.org/api/v2/datasets/doi%3AID`

| Source | ID |
| --- | --- |
| `dryad` | DOI |
| `uc-berkeley-research-data` | DOI. Add `&affiliation=https%3A%2F%2Fror.org%2F01an7q238` to the search |

## Dataverse

Search: `https://HOST/api/search?q=WORDS&type=dataset&fq=publicationStatus%3APublished&per_page=5&start=0`

Record: `https://HOST/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3AID`

| Source | HOST | ID |
| --- | --- | --- |
| `harvard-dataverse` | dataverse.harvard.edu | DOI |
| `yale-dataverse` | dataverse.yale.edu | DOI |
| `ucla-dataverse` | dataverse.ucla.edu | DOI |
| `chop-dataverse` | dataverse.harvard.edu | DOI. Add `&subtree=chop` to the search, and count a record only if that search lists it |

## Internet Archive

Search: `https://archive.org/advancedsearch.php?q=%22WORD1%22+AND+%22WORD2%22&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=creator&fl%5B%5D=date&fl%5B%5D=mediatype&rows=5&page=1&output=json`

Record: `https://archive.org/metadata/ID`

| Source | ID |
| --- | --- |
| `internet-archive` | Item identifier |

The record also lists every file with its size, MD5 and SHA-1. To narrow a search, add `+AND+mediatype%3Atexts`, `+AND+collection%3ANAME` or `+AND+year%3A%5B1900+TO+1950%5D` to the words.

## OpenAlex by repository

Search: `https://api.openalex.org/works?filter=locations.source.id%3AREPOSITORY&per_page=5&search=WORDS&select=id,display_name,publication_date,authorships,locations`

Record: `https://api.openalex.org/works/doi:ID?select=id,doi,display_name,type,publication_date,authorships,locations`

| Source | REPOSITORY | ID |
| --- | --- | --- |
| `biorxiv` | S4306402567 | DOI |
| `medrxiv` | S3005729997 | DOI |
| `pubmed-central` | S2764455111 | DOI. For a PMC number, write `pmcid:PMC1234567` in place of `doi:ID` |
| `dandi` | S7407051056 | DOI |
| `physionet` | S7407052086 | DOI |
| `cshl` | S4306402288 | DOI |
| `rockefeller` | S4377196535 | DOI |

The same two addresses work for every row of `data/repositories.json` that starts with `OpenAlex`. Put its ID in place of `REPOSITORY`. Count a record only if that repository is one of its `locations`, and give the link of that location.

## OpenAlex for U.S. research

Search: `https://api.openalex.org/works?search=WORDS&filter=authorships.institutions.country_code%3AUS%2Copen_access.any_repository_has_fulltext%3Atrue&per_page=5&page=1&select=id,doi,display_name,type,publication_date,authorships,locations`

Record: `https://api.openalex.org/works/ID?select=id,doi,display_name,type,publication_date,authorships,locations`

| Source | ID |
| --- | --- |
| `us-research` | OpenAlex ID, such as W2302501749, or `doi:` and the DOI |

## Other repositories

For a row of `data/repositories.json` that starts with `OpenAIRE`:

Search: `https://api.openaire.eu/graph/v4/research-products?filter=instances.hostedBy.key%3AREPOSITORY&page_size=5&search=WORDS&select=id,mainTitle,publicationDate,authors.fullName,instances`

Record: `https://api.openaire.eu/graph/v4/research-products?filter=id:ID&page_size=1&select=id,mainTitle,publicationDate,authors.fullName,instances`

Write `::` in a repository ID as `%3A%3A`. For a row that starts with `DataCite`, use the first search on this page with the row's ID as `CLIENT`, and leave out `prefix`.

For a repository that is not in the list, look its name up at OpenAlex:

`https://api.openalex.org/sources?search=WORDS&filter=type:repository&per_page=10&select=id,display_name,host_organization_name,country_code,homepage_url`

Use the part of `id` that starts with `S`. If the name is not there, search the web for the repository's own site and search there.

## NASA Earthdata

Search: `https://cmr.earthdata.nasa.gov/search/collections.json?keyword=WORDS&page_size=5&page_num=1`

Record: `https://cmr.earthdata.nasa.gov/search/collections.json?concept_id=ID&page_size=1`

| Source | ID |
| --- | --- |
| `earthdata` | CMR concept ID, such as C2586786218-POCLOUD |

## USGS ScienceBase

Search: `https://www.sciencebase.gov/catalog/items?q=WORDS&format=json&max=5&offset=0`

Record: `https://www.sciencebase.gov/catalog/item/ID?format=json`

| Source | ID |
| --- | --- |
| `sciencebase` | 24-character item ID |

## Department of Energy

Search: `https://www.osti.gov/api/v1/records?q=WORDS&rows=5&page=1`

Record: `https://www.osti.gov/api/v1/records/ID`

| Source | ID |
| --- | --- |
| `osti` | OSTI number |

## EPA Toxics Release Inventory

Search: `https://data.epa.gov/dmapservice/tri.tri_facility/facility_name/contains/WORDS/sort/tri_facility_id:asc/1:5/json`

Record: `https://data.epa.gov/dmapservice/tri.tri_facility/tri_facility_id/equals/ID/1:2/json`

| Source | ID |
| --- | --- |
| `epa` | 15-character TRI facility ID |

Search with part of the facility's name in capital letters. Write a space as `%20`.

## NOAA water levels

Search: `https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels`

Record: `https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/ID.json`

| Source | ID |
| --- | --- |
| `noaa` | 7-digit station ID |

The search address returns every station. Look for the name, ID or state in it. The list is long, so if it is cut off, find the station ID with web search and open the record.

## Bureau of Land Management

Search: `https://gis.blm.gov/natl/rest/services?f=json`

Record: `https://gis.blm.gov/natl/rest/services/ID?f=json`

| Source | ID |
| --- | --- |
| `blm` | Folder or service path. The search address lists the folders |

## Bureau of Labor Statistics

Search: `https://api.bls.gov/publicAPI/v2/surveys`

Record: `https://api.bls.gov/publicAPI/v2/surveys/ID`

| Source | ID |
| --- | --- |
| `bls` | Two-letter survey code. The search address lists the surveys |

For an exact data series, open `https://api.bls.gov/publicAPI/v2/timeseries/data/SERIES`.

## Northwestern's Prism

Search: `https://prism.northwestern.edu/api/records?q=WORDS&size=5&page=1`

Record: `https://prism.northwestern.edu/api/records/ID`

| Source | ID |
| --- | --- |
| `northwestern-prism` | Record ID, such as abcde-12345 |

## ClinicalTrials.gov

Search: `https://clinicaltrials.gov/api/v2/studies?query.term=WORDS&query.lead=SPONSOR&pageSize=5&countTotal=true&fields=NCTId,BriefTitle,OverallStatus,StartDate,LastUpdatePostDate,LeadSponsorName,HasResults`

Record: `https://clinicaltrials.gov/api/v2/studies/ID?fields=NCTId,BriefTitle,OfficialTitle,OverallStatus,StartDate,LastUpdatePostDate,LeadSponsorName,HasResults,StudyType,Phase,Condition,EnrollmentCount,BriefSummary`

| Source | SPONSOR | ID |
| --- | --- | --- |
| `gsk` | GlaxoSmithKline | NCT number |
| `regeneron` | Regeneron+Pharmaceuticals | NCT number |

Count a trial only if the company is its lead sponsor.

## Europe PMC

Search: `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%28%22WORD1%22+AND+%22WORD2%22%29+AND+SCOPE+AND+SRC%3AMED&format=json&resultType=lite&pageSize=5`

Record: `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3AID+AND+SCOPE+AND+SRC%3AMED&format=json&resultType=core&pageSize=5`

| Source | SCOPE | ID |
| --- | --- | --- |
| `monell` | AFF%3A%22Monell+Chemical+Senses%22 | PubMed ID |
| `genie` | %22Project+GENIE%22 | PubMed ID |

## cBioPortal

Search: `https://www.cbioportal.org/api/studies?keyword=WORDS&projection=SUMMARY&pageSize=5&pageNumber=0`

Record: `https://www.cbioportal.org/api/studies/ID`

| Source | ID |
| --- | --- |
| `msk-cbioportal` | Study ID |

## Wistar datasets in GEO

Search: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=gds&retmode=json&term=%28WORD1+AND+WORD2%29+AND+%28%22The+Wistar+Institute%22%5BINST%5D+OR+%22Wistar+Institute%22%5BINST%5D+OR+Wistar*%5BINST%5D%29+AND+gse%5BETYP%5D&retmax=5&retstart=0`

Record: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=gds&retmode=json&term=ID%5BACCN%5D+AND+%28%22The+Wistar+Institute%22%5BINST%5D+OR+%22Wistar+Institute%22%5BINST%5D+OR+Wistar*%5BINST%5D%29+AND+gse%5BETYP%5D&retmax=5&retstart=0`

| Source | ID |
| --- | --- |
| `wistar` | GSE accession |

Both addresses return numbers in `idlist`. For the titles, open `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=gds&retmode=json&id=NUMBERS`, with commas between the numbers. If the answer says that a phrase was not found, there is no match.

## gnomAD genes

Search: `https://gnomad.broadinstitute.org/api?query=query%28%24q%3AString%21%29%7Bgene_search%28query%3A%24q%2Creference_genome%3AGRCh38%29%7Bensembl_id+symbol%7D%7D&variables=%7B%22q%22%3A%22WORDS%22%7D`

Record: `https://gnomad.broadinstitute.org/api?query=query%28%24id%3AString%2C%24symbol%3AString%29%7Bgene%28gene_id%3A%24id%2Cgene_symbol%3A%24symbol%2Creference_genome%3AGRCh38%29%7Bgene_id+gene_version+symbol+name+chrom+start+stop+strand+hgnc_id+ncbi_id+omim_id+canonical_transcript_id%7D%7D&variables=%7B%22id%22%3A%22ID%22%7D`

| Source | ID |
| --- | --- |
| `gnomad` | Ensembl gene ID, such as ENSG00000012048. Search with a gene symbol to find it |

Link the gene's page, `https://gnomad.broadinstitute.org/gene/ID?dataset=gnomad_r4`. This looks up genes only, not variants.

## Specimens in GBIF

Search: `https://api.gbif.org/v1/occurrence/search?datasetKey=DATASET&q=WORDS&limit=5&offset=0`

Record: `https://api.gbif.org/v1/occurrence/ID`

| Source | DATASET | ID |
| --- | --- | --- |
| `ans-malacology` | 86b50d88-f762-11e1-a439-00145eb45e9a | GBIF occurrence number |
| `harvard-mcz` | 4bfac3ea-8763-4f4b-a71a-76a6f5f243d3 | GBIF occurrence number |
| `harvard-herbaria` | 861e6afe-f762-11e1-a439-00145eb45e9a | GBIF occurrence number |
| `nybg-herbarium` | d415c253-4d61-4459-9d25-4015b9084fb0 | GBIF occurrence number |

Check that the record's `datasetKey` is the one in the row.

## City and state open data

Search: `https://api.us.socrata.com/api/catalog/v1?domains=DOMAIN&search_context=DOMAIN&q=WORDS&limit=5&offset=0`

Record: `https://api.us.socrata.com/api/catalog/v1?domains=DOMAIN&ids=ID`

| Source | DOMAIN | ID |
| --- | --- | --- |
| `nyc-open-data` | data.cityofnewyork.us | Dataset ID, such as c3uy-2p5r |
| `open-new-york` | data.ny.gov | Dataset ID, such as 9uuk-x7vh |
| `new-jersey-open-data` | data.nj.gov | Dataset ID, such as k9xb-zgh4 |
| `connecticut-open-data` | data.ct.gov | Dataset ID, such as a2dg-ei3x |
| `delaware-open-data` | data.delaware.gov | Dataset ID, such as uf6s-32ap |
| `cambridge-open-data` | data.cambridgema.gov | Dataset ID, such as vj95-me7d |

A dataset's page is `https://DOMAIN/d/ID`.

## Analyze Boston

Search: `https://data.boston.gov/api/3/action/package_search?q=WORDS&rows=5&start=0`

Record: `https://data.boston.gov/api/3/action/package_show?id=ID`

| Source | ID |
| --- | --- |
| `analyze-boston` | Dataset ID, or the short name in its link |

## MassGIS

Search: `https://gis.data.mass.gov/api/search/v1/collections/dataset/items?q=WORDS&limit=5&startindex=1`

Record: `https://gis.data.mass.gov/api/search/v1/collections/dataset/items/ID`

| Source | ID |
| --- | --- |
| `massgis` | 32-character item ID |

## OpenDataPhilly

Search: `https://opendataphilly.org/data.json`

Record: `https://opendataphilly.org/data.json`

| Source | ID |
| --- | --- |
| `open-data-philly` | Short name in the dataset's link |

This one address holds the whole catalog. Look for the words in it. If it is cut off, use web search on opendataphilly.org. A dataset's page is `https://opendataphilly.org/datasets/ID/`.

## Traffic counts near Philadelphia

Search: `https://arcgis.dvrpc.org/portal/rest/services/transportation/TrafficCounts/FeatureServer/0/query?where=%28UPPER%28road%29+LIKE+%27%25WORD1%25%27+OR+UPPER%28mun_name%29+LIKE+%27%25WORD1%25%27+OR+UPPER%28co_name%29+LIKE+%27%25WORD1%25%27+OR+rdprefix%3D%27WORD1%27%29&outFields=*&returnGeometry=false&orderByFields=setdate+DESC%2Crecordnum+DESC&resultRecordCount=5&resultOffset=0&f=json`

Record: `https://arcgis.dvrpc.org/portal/rest/services/transportation/TrafficCounts/FeatureServer/0/query?where=recordnum%3DID&outFields=*&returnGeometry=false&f=json`

| Source | ID |
| --- | --- |
| `dvrpc` | Record number |

`WORD1` is one word of a road, town or county, in capital letters. Use letters and digits only. Leave out words such as Street or Road.
