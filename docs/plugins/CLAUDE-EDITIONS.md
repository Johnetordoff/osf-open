# Claude Editions

Claude versions of John Tordoff's ChatGPT plugins, apart from the R1 university Finders. Add the marketplace once, then install only the plugins you need. Each one adds tools to every session.

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-arxiv@osf-open-plugins
```

In the Claude app or on claude.ai, you can add the marketplace and the plugins [without a terminal](../../clients/INSTALL.md#finders--search-research-repositories).

## Open Scholarship Finders

Open Scholarship Finders holds the work of all 351 single plugins, the R1 university Finders and Study Ledger included. It adds skills and no tools, so it does not slow a session down, and it also works in Claude chat and Cowork. If you install it, you do not need the single plugins below.

```sh
claude plugin install open-scholarship-finders@osf-open-plugins
```

| Plugin | What it does |
| --- | --- |
| [Open Scholarship Finders](../../claude/open-scholarship-finders-scripts/README.md) | Search research repositories, universities, science agencies and open data. Check and cite a record, trace U.S. funding, find retractions and reuse rights, and translate open papers. Read-only. |

This is the edition with scripts. There is a second one, with the same name, so install only one:

| | Edition with scripts | Edition without scripts |
| --- | --- | --- |
| Folder | [`claude/open-scholarship-finders-scripts`](../../claude/open-scholarship-finders-scripts/README.md) | [`plugins/open-scholarship-finders`](../../plugins/open-scholarship-finders/README.md) |
| Version | 0.3.11 | 0.4.3 |
| Install | From this GitHub marketplace, with the command above | From Anthropic's plugin directory, when it is listed there |
| Lookups | Its scripts send search words and record IDs straight to the listed sites. Three skills can also use Claude's own web search and page reading | Claude's own page reading sends them to the listed sites, and web search sends words to the app's search service |
| Repositories in the plugin | More than 13,000 | 715. The name of any other one goes to OpenAlex |
| The 7 [direct R1 Finders](../../plugins/r1-direct/README.md) | Included | Not included. Their sites set limits that only a script can keep |
| Checks | The scripts check each answer | Claude reads the answers itself |

A higher version number does not make the second edition an update of the first. To try it from a copy of this repository, run `claude --plugin-dir plugins/open-scholarship-finders`.

## Preprints, articles and registrations

| Plugin | What it does |
| --- | --- |
| [Finder for arXiv](../../plugins/claude/finder-for-arxiv/README.md) | Search arXiv preprints indexed by DataCite or check an arXiv ID or DOI. Public citation metadata with source links. |
| [Finder for bioRxiv](../../plugins/claude/finder-for-biorxiv/README.md) | Search bioRxiv biology preprints or check a preprint DOI. Public citation metadata with source links. |
| [Finder for medRxiv](../../plugins/claude/finder-for-medrxiv/README.md) | Search medRxiv health-science preprints or check a preprint DOI. Public citation metadata with source links. |
| [Finder for PubMed Central](../../plugins/claude/finder-for-pubmed-central/README.md) | Search PubMed Central articles or check a PMCID. Public citation metadata with source links, not full text. |
| [Finder for OSF Preprints](../../plugins/claude/finder-for-osf-preprints/README.md) | Search public OSF preprints and check an exact preprint version. Metadata with source links. |
| [Finder for OSF Registrations](../../plugins/claude/finder-for-osf-registrations/README.md) | Search public OSF registrations and check a registered study plan. Metadata with source links. |

## Open data, collections and biomedical sources

| Plugin | What it does |
| --- | --- |
| [Finder for Analyze Boston](../../plugins/claude/finder-for-analyze-boston/README.md) | Search City of Boston open datasets and check an exact record. Public metadata with source links. |
| [Finder for Academy of Natural Sciences Malacology](../../plugins/claude/finder-for-ans-malacology/README.md) | Search mollusk specimen records from the Academy of Natural Sciences in GBIF and check an exact record. Public metadata with source links. |
| [Finder for Cambridge Open Data](../../plugins/claude/finder-for-cambridge-open-data/README.md) | Search City of Cambridge, Massachusetts open datasets and check an exact record. Public metadata with source links. |
| [Finder for Connecticut Open Data](../../plugins/claude/finder-for-connecticut-open-data/README.md) | Search State of Connecticut open datasets and check an exact record. Public metadata with source links. |
| [Finder for DANDI Archive](../../plugins/claude/finder-for-dandi/README.md) | Search published neuroscience datasets in the DANDI Archive and check an exact record. Public metadata with source links. |
| [Finder for Delaware Open Data](../../plugins/claude/finder-for-delaware-open-data/README.md) | Search State of Delaware open datasets and check an exact record. Public metadata with source links. |
| [Finder for DVRPC Traffic Data](../../plugins/claude/finder-for-dvrpc/README.md) | Search Philadelphia-region traffic count layers from DVRPC and check an exact record. Public metadata with source links. |
| [Finder for AACR Project GENIE](../../plugins/claude/finder-for-genie/README.md) | Search AACR Project GENIE release documentation and public literature citations and check an exact record. Public metadata with source links. |
| [Finder for Broad gnomAD](../../plugins/claude/finder-for-gnomad/README.md) | Search gnomAD gene reference metadata by exact symbol and check an exact record. Public metadata with source links. |
| [Finder for Harvard University Herbaria](../../plugins/claude/finder-for-harvard-herbaria/README.md) | Search plant specimen records from the Harvard University Herbaria in GBIF and check an exact record. Public metadata with source links. |
| [Finder for Harvard Museum of Comparative Zoology](../../plugins/claude/finder-for-harvard-mcz/README.md) | Search animal specimen records from the Harvard Museum of Comparative Zoology in GBIF and check an exact record. Public metadata with source links. |
| [Finder for MIT J-PAL Dataverse](../../plugins/claude/finder-for-jpal-dataverse/README.md) | Search the MIT J-PAL collection in Harvard Dataverse and check an exact record. Public metadata with source links. |
| [Finder for MassGIS Data Hub](../../plugins/claude/finder-for-massgis/README.md) | Search Massachusetts geospatial datasets in the MassGIS Data Hub and check an exact record. Public metadata with source links. |
| [Finder for New Jersey Open Data](../../plugins/claude/finder-for-new-jersey-open-data/README.md) | Search State of New Jersey open datasets and check an exact record. Public metadata with source links. |
| [Finder for New York Botanical Garden Herbarium](../../plugins/claude/finder-for-nybg-herbarium/README.md) | Search plant specimen records from the New York Botanical Garden in GBIF and check an exact record. Public metadata with source links. |
| [Finder for NYC Open Data](../../plugins/claude/finder-for-nyc-open-data/README.md) | Search New York City open datasets and check an exact record. Public metadata with source links. |
| [Finder for OpenDataPhilly](../../plugins/claude/finder-for-open-data-philly/README.md) | Search Philadelphia-region open datasets in OpenDataPhilly and check an exact record. Public metadata with source links. |
| [Finder for Open New York State](../../plugins/claude/finder-for-open-new-york/README.md) | Search New York State open datasets and check an exact record. Public metadata with source links. |
| [Finder for PhysioNet DOI Catalog](../../plugins/claude/finder-for-physionet/README.md) | Search PhysioNet datasets by DataCite DOI and check an exact record. Public metadata with source links. |
| [Finder for Tufts Dataverse](../../plugins/claude/finder-for-tufts-dataverse/README.md) | Search the Tufts collection in Harvard Dataverse and check an exact record. Public metadata with source links. |

## European universities

| Plugin | What it does |
| --- | --- |
| [Finder for University of Amsterdam](../../plugins/claude/finder-for-amsterdam/README.md) | Search public University of Amsterdam research records in UvA-DARE through the OpenAIRE index and check an exact record. Metadata with source links. |
| [Finder for University of Barcelona](../../plugins/claude/finder-for-barcelona/README.md) | Search public University of Barcelona research records in Dipòsit Digital and check an exact record. Metadata with source links. |
| [Finder for University of Freiburg](../../plugins/claude/finder-for-freiburg/README.md) | Search public University of Freiburg research records in FreiDok Plus and check an exact record. Metadata with source links. |
| [Finder for Heidelberg University](../../plugins/claude/finder-for-heidelberg/README.md) | Search public Heidelberg University research records in heiDOK through the OpenAIRE index and check an exact record. Metadata with source links. |
| [Finder for University of Helsinki and Helda Client Organisations](../../plugins/claude/finder-for-helsinki/README.md) | Search public research records in Helda from the University of Helsinki and partner organisations and check an exact record. Metadata with source links. |
| [Finder for Leiden University and LUMC Collections](../../plugins/claude/finder-for-leiden/README.md) | Search public Leiden University and LUMC research records in Leiden Repository through the OpenAIRE index and check an exact record. Metadata with source links. |
| [Finder for KU Leuven Association](../../plugins/claude/finder-for-leuven/README.md) | Search public KU Leuven Association research records in Lirias and check an exact record. Metadata with source links. |
| [Finder for Lund University](../../plugins/claude/finder-for-lund/README.md) | Search public Lund University research records in LUP and check an exact record. Metadata with source links. |
| [Finder for University of Milan](../../plugins/claude/finder-for-milan/README.md) | Search public University of Milan research records in AIR through the OpenAIRE index and check an exact record. Metadata with source links. |
| [Finder for Trinity College Dublin](../../plugins/claude/finder-for-trinity/README.md) | Search public Trinity College Dublin research records in TARA through the OpenAIRE index and check an exact record. Metadata with source links. |

## US universities outside the R1 list

| Plugin | What it does |
| --- | --- |
| [Finder for Abilene Christian University Honors Works](../../plugins/claude/finder-for-acu-honors/README.md) | Search public Abilene Christian University honors works and check an exact record. Metadata with source links. |
| [Finder for Des Moines University Physician Associate Student Works](../../plugins/claude/finder-for-des-moines-pa/README.md) | Search public Des Moines University Physician Associate student works and check an exact record. Metadata with source links. |
| [Finder for Middle Tennessee State University Records in JEWLScholar](../../plugins/claude/finder-for-mtsu-jewlscholar/README.md) | Search public Middle Tennessee State University records in JEWLScholar and check an exact record. Metadata with source links. |
| [Finder for Oakland University Repository Records](../../plugins/claude/finder-for-oakland-university-repository/README.md) | Search public Oakland University repository records and check an exact record. Metadata with source links. |
| [Finder for University of Nebraska at Kearney Art 895 Research Papers](../../plugins/claude/finder-for-unk-art-papers/README.md) | Search public University of Nebraska at Kearney Art 895 research papers and check an exact record. Metadata with source links. |

## Science agencies and institutes (run on your computer, need Python 3.12)

| Plugin | What it does |
| --- | --- |
| [Finder for NASA Earthdata](../../plugins/claude/finder-for-earthdata/README.md) | Search Earth observation collections and check an exact record. Public metadata with source links. |
| [Finder for USGS ScienceBase](../../plugins/claude/finder-for-sciencebase/README.md) | Search USGS research items and check an exact record. Public metadata with source links. |
| [Finder for DOE OSTI](../../plugins/claude/finder-for-osti/README.md) | Search Department of Energy research records and check an exact record. Public metadata with source links. |
| [Finder for Smithsonian Research Data](../../plugins/claude/finder-for-smithsonian/README.md) | Search Smithsonian datasets in DataCite and check an exact record. Public metadata with source links. |
| [Finder for Francis Crick Institute](../../plugins/claude/finder-for-crick/README.md) | Search Francis Crick Institute datasets in DataCite and check an exact record. Public metadata with source links. |
| [Finder for Janelia Research Campus](../../plugins/claude/finder-for-janelia/README.md) | Search Janelia datasets in DataCite and check an exact record. Public metadata with source links. |
| [Finder for USDA Ag Data Commons](../../plugins/claude/finder-for-usda/README.md) | Search agricultural datasets in DataCite and check an exact record. Public metadata with source links. |
| [Finder for EPA Toxics Release Inventory](../../plugins/claude/finder-for-epa/README.md) | Search facilities in the EPA TRI directory and check an exact record. Public metadata with source links. |
| [Finder for NOAA CO-OPS](../../plugins/claude/finder-for-noaa/README.md) | Search water-level station metadata and check an exact record. Public metadata with source links. |
| [Finder for BLM National GIS](../../plugins/claude/finder-for-blm/README.md) | Search Bureau of Land Management map service metadata and check an exact record. Public metadata with source links. |
| [Finder for BLS Surveys and Series](../../plugins/claude/finder-for-bls/README.md) | Search Bureau of Labor Statistics surveys and series and check an exact record. Public metadata with source links. |

## University and institute repositories (run on your computer, need Python 3.12)

Each one is fixed to a single repository. OpenAlex limits how many anonymous requests you can make each day.

UCLA Library switched off its Dataverse for the winter closure, so Finder for UCLA Dataverse could not be checked live on 24 December 2026. It reports that the repository is unavailable until the site is back.

| Plugin | What it does |
| --- | --- |
| [Finder for Oxford University Research Archive](../../plugins/claude/finder-for-oxford-ora/README.md) | Search public research records in the Oxford University Research Archive (ORA) through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Cambridge Apollo](../../plugins/claude/finder-for-cambridge-apollo/README.md) | Search public research records in Apollo, the University of Cambridge repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for UCL Research Data Repository](../../plugins/claude/finder-for-ucl-research-data-repository/README.md) | Search public datasets and other outputs in the University College London Research Data Repository through DataCite and check an exact record. Metadata with source links. |
| [Finder for Edinburgh DataShare](../../plugins/claude/finder-for-edinburgh-datashare/README.md) | Search public datasets in Edinburgh DataShare, the University of Edinburgh data repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Zurich ZORA](../../plugins/claude/finder-for-zurich-zora/README.md) | Search public research records in the Zurich Open Repository and Archive (ZORA) of the University of Zurich through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for ETH Zurich Research Collection](../../plugins/claude/finder-for-eth-zurich-research-collection/README.md) | Search public research records in the ETH Zurich Research Collection through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for EPFL Infoscience](../../plugins/claude/finder-for-epfl-infoscience/README.md) | Search public research records in Infoscience, the EPFL repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for CERN Repository](../../plugins/claude/finder-for-cern-institutional-repository/README.md) | Search public research records in the CERN Repository through DataCite and check an exact record. Metadata with source links. |
| [Finder for Toronto TSpace](../../plugins/claude/finder-for-toronto-tspace/README.md) | Search public research records in TSpace, the University of Toronto repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for UBC cIRcle](../../plugins/claude/finder-for-ubc-circle/README.md) | Search public research records in cIRcle, the University of British Columbia repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Cornell eCommons](../../plugins/claude/finder-for-cornell-ecommons/README.md) | Search public research records in eCommons, the Cornell University repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Michigan Deep Blue](../../plugins/claude/finder-for-michigan-deep-blue/README.md) | Search public research records in Deep Blue, the University of Michigan repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Yale Dataverse](../../plugins/claude/finder-for-yale-dataverse/README.md) | Search published datasets in Yale Dataverse and check an exact record. Public metadata with source links. |
| [Finder for UCLA Dataverse](../../plugins/claude/finder-for-ucla-dataverse/README.md) | Search published datasets in UCLA Dataverse and check an exact record. Public metadata with source links. |
| [Finder for Northwestern Prism](../../plugins/claude/finder-for-northwestern-prism/README.md) | Search published records in Prism, the Northwestern University repository for health sciences, and check an exact record. Public metadata with source links. |
| [Finder for Tecnológico de Monterrey](../../plugins/claude/finder-for-tec-de-monterrey/README.md) | Search public research records in the institutional repository of Tecnológico de Monterrey through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for UNAM Tesis Digitales](../../plugins/claude/finder-for-unam-tesis-digitales/README.md) | Search public theses in Tesis Digitales, the thesis collection of Universidad Nacional Autónoma de México, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Universidad de Buenos Aires](../../plugins/claude/finder-for-uba-repositorio-digital/README.md) | Search public research records in the Repositorio Digital Institucional of Universidad de Buenos Aires through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Kyoto University KURENAI](../../plugins/claude/finder-for-kyoto-kurenai/README.md) | Search public research records in KURENAI, the Kyoto University repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for UTokyo Repository](../../plugins/claude/finder-for-utokyo-repository/README.md) | Search public research records in the University of Tokyo repository through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for ScholarBank@NUS](../../plugins/claude/finder-for-nus-scholarbank/README.md) | Search public research records in ScholarBank@NUS, the National University of Singapore repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Melbourne Minerva Access](../../plugins/claude/finder-for-melbourne-minerva-access/README.md) | Search public research records in Minerva Access, the University of Melbourne repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Monash Bridges](../../plugins/claude/finder-for-monash-bridges/README.md) | Search public datasets, theses and other outputs in Bridges, the Monash University repository, through DataCite and check an exact record. Metadata with source links. |
| [Finder for UNSWorks](../../plugins/claude/finder-for-unsworks/README.md) | Search public research records in UNSWorks, the UNSW Sydney repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Auckland ResearchSpace](../../plugins/claude/finder-for-auckland-researchspace/README.md) | Search public research records in ResearchSpace, the University of Auckland repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for University of Nairobi Research Archive](../../plugins/claude/finder-for-nairobi-research-archive/README.md) | Search public research records in the University of Nairobi Research Archive through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Pretoria UPSpace](../../plugins/claude/finder-for-pretoria-upspace/README.md) | Search public research records in UPSpace, the University of Pretoria repository, through the OpenAlex index and check an exact record. Metadata with source links. |
| [Finder for Cape Town ZivaHub](../../plugins/claude/finder-for-cape-town-zivahub/README.md) | Search public datasets and other outputs in ZivaHub, the University of Cape Town data repository, through the OpenAlex index and check an exact record. Metadata with source links. |

## Translation and US research services

| Plugin | What it does |
| --- | --- |
| [Scientific Paper Translator](../../plugins/claude/scientific-paper-translator/README.md) | Translate public scientific papers between Arabic, Chinese, English, French, Russian and Spanish, then check numbers, units and citations. |
| [American Research Plugin](../../plugins/claude/american-research/README.md) | Find U.S. research repositories, papers and datasets in six languages. |
| [U.S. Government-Funded Research](../../plugins/claude/us-government-funded-research/README.md) | Trace U.S. public research funding, awards and repository sponsors in six languages. |

## Institutions and archives (run on your computer, need Python 3.12)

| Plugin | What it does |
| --- | --- |
| [Finder for CHOP Dataverse](../../plugins/finder-for-chop-dataverse/README.md) | Search the Children's Hospital of Philadelphia collection in Harvard Dataverse and check an exact dataset DOI. Public metadata with source links. |
| [Finder for GSK Study Register](../../plugins/finder-for-gsk/README.md) | Search trial registrations with GSK as the lead sponsor and check an exact NCT number. ClinicalTrials.gov metadata with source links. |
| [Finder for Internet Archive](../../plugins/finder-for-internet-archive/README.md) | Search the Internet Archive for research items, read an item's metadata and file list, and check a backup against your own checksums. Public metadata with source links. |
| [Finder for Monell Chemical Senses Center](../../plugins/finder-for-monell/README.md) | Search PubMed articles by Monell Chemical Senses Center authors on taste and smell, and check an exact PubMed ID. Metadata with source links. |
| [Finder for Memorial Sloan Kettering cBioPortal](../../plugins/finder-for-msk-cbioportal/README.md) | Search public cancer genomics studies on the cBioPortal site that Memorial Sloan Kettering hosts, and check an exact study ID. Study metadata with source links. |
| [Finder for Regeneron Clinical Research](../../plugins/finder-for-regeneron/README.md) | Search trial registrations with Regeneron as the lead sponsor and check an exact NCT number. ClinicalTrials.gov metadata with source links. |
| [Finder for UC Berkeley Research Data](../../plugins/finder-for-uc-berkeley-research-data/README.md) | Search datasets in Dryad by UC Berkeley authors and check an exact dataset DOI. Public metadata with source links. |
| [Finder for The Wistar Institute](../../plugins/finder-for-wistar/README.md) | Search GEO datasets submitted by The Wistar Institute and check an exact GSE accession. Public metadata with source links. |

## Institution guides

These have no server. Claude follows the guide with its own web search and opens each record at the source.

| Plugin | What it does |
| --- | --- |
| [Finder for Biogen Clinical Research](../../plugins/claude-skills/finder-for-biogen/README.md) | Find clinical trials with Biogen as the lead sponsor and check an exact NCT number. Works through Claude's own web search. |
| [Finder for Boston Children's Hospital GEO](../../plugins/claude-skills/finder-for-boston-childrens-geo/README.md) | Find GEO datasets submitted by Boston Children's Hospital and check an exact accession. Works through Claude's own web search. |
| [Finder for Broad Institute DepMap](../../plugins/claude-skills/finder-for-broad-depmap/README.md) | Find Broad Institute DepMap releases and datasets and check an exact version. Works through Claude's own web search. |
| [Finder for Broad Institute Single Cell Portal](../../plugins/claude-skills/finder-for-broad-single-cell/README.md) | Find studies in the Broad Institute Single Cell Portal and check an exact SCP accession. Works through Claude's own web search. |
| [Finder for Cold Spring Harbor Laboratory](../../plugins/claude-skills/finder-for-cshl/README.md) | Find items in the Cold Spring Harbor Laboratory repository and check an exact record. Works through Claude's own web search. |
| [Finder for Dana-Farber Cancer Institute GEO](../../plugins/claude-skills/finder-for-dana-farber-geo/README.md) | Find GEO datasets submitted by Dana-Farber Cancer Institute and check an exact accession. Works through Claude's own web search. |
| [Finder for New York Genome Center](../../plugins/claude-skills/finder-for-nygc/README.md) | Find New York Genome Center publications and GEO datasets and check an exact record. Works through Claude's own web search. |
| [Finder for Rockefeller University Digital Commons](../../plugins/claude-skills/finder-for-rockefeller/README.md) | Find theses, articles and data in Rockefeller University's Digital Commons and check an exact record. Works through Claude's own web search. |
| [Finder for Whitehead Institute GEO](../../plugins/claude-skills/finder-for-whitehead-geo/README.md) | Find GEO datasets submitted by the Whitehead Institute and check an exact accession. Works through Claude's own web search. |

## Checks on papers and evidence

Small Python scripts that Claude runs, with public identifiers only. They need Python 3.10 or newer.

| Plugin | What it does |
| --- | --- |
| [Finder for Retractions & Corrections](../../plugins/claude-skills/finder-for-retractions/README.md) | Check a list of DOIs for retractions, corrections, withdrawals and expressions of concern in Crossref. See each notice, the paper it affects and anything left unchecked. |
| [Finder for Replications](../../plugins/claude-skills/finder-for-replications/README.md) | Find possible replications of a study and check whether one cites the original DOI. A citation alone does not show an independent replication. |
| [Finder for Negative Results](../../plugins/claude-skills/finder-for-negative-results/README.md) | Find papers whose titles report null results, and check a candidate by its DOI. A title match is a lead, so read the full study before you use it. |
| [Finder for Study Families](../../plugins/claude-skills/finder-for-study-families/README.md) | Trace links between preprints, articles and registrations, and flag shared trial numbers or repeated DOIs before you pool results. |
| [Finder for Missing Data & Code](../../plugins/claude-skills/finder-for-missing-data-code/README.md) | Turn a data availability statement into a checklist of datasets, code and supplements, then check their DOI and GitHub records. Does not open files or test whether results reproduce. |
| [Finder for Reuse Rights](../../plugins/claude-skills/finder-for-reuse-rights/README.md) | Check the license evidence for papers, datasets and software, and draft conditional credit lines. Flags figures and versions that need their own check. Not legal clearance. |
| [Finder for Research Conflicts](../../plugins/claude-skills/finder-for-research-conflicts/README.md) | Compare the funders and affiliations on a published paper with organizations named in public disclosures. Flags shared names. Makes no misconduct findings. |
| [Finder for Research Funding](../../plugins/claude-skills/finder-for-research-funding/README.md) | Search open Grants.gov opportunities by topic, sorted by closing date, with missing deadlines flagged. Confirm eligibility and terms with the agency. |
| [Finder for Research Continuity](../../plugins/claude-skills/finder-for-research-continuity/README.md) | Rank research data, code and documents that need a backup or a new owner before access ends. Works offline, with an optional check of a public GitHub repository. |
| [Methodical Paper Review](../../plugins/claude-skills/methodical-paper-review/README.md) | Critically review a published journal paper: methods, bias, statistics, uncertainty and claims, with a check for retraction notices. Gives findings in words, never a score. |

## U.S. court sources

Offline directories of official court sites. They need Python 3.10 or newer.

| Plugin | What it does |
| --- | --- |
| [Court Atlas](../../plugins/claude-skills/court-atlas/README.md) | Find the official source for opinions of U.S. federal, state, territorial and specialized courts, with access notes. An offline directory of 277 entries, not a case search. |
| [Finder for U.S. Federal Courts](../../plugins/claude-skills/finder-for-us-federal-courts/README.md) | Find where U.S. federal courts publish opinions, by court name, code or state. An offline directory of 202 entries, not a case search. |
| [Finder for U.S. State Courts](../../plugins/claude-skills/finder-for-us-state-courts/README.md) | Find the official court sites of the 50 states, D.C. and five territories, with access notes. An offline directory of 56 entries, not a case search. |
| [Finder for U.S. Specialized Courts](../../plugins/claude-skills/finder-for-us-specialty-courts/README.md) | Find official sources for specialized, military, administrative and tribal courts in the U.S. An offline directory of 19 entries, not a case search. |
| [Finder for Supreme Court of the United States](../../plugins/claude-skills/finder-for-us-court-federal-scotus/README.md) | Find the official source for U.S. Supreme Court opinions, with access notes. An offline directory entry, not a case search. |
| [Finder for United States Court of Appeals for the Second Circuit](../../plugins/claude-skills/finder-for-us-court-govinfo-ca2/README.md) | Find the official source for opinions of the U.S. Court of Appeals for the Second Circuit, with access notes. An offline directory entry, not a case search. |

## Translation into Spanish, Bengali and Swahili

| Plugin | What it does |
| --- | --- |
| [Traductor Científico Español](../../plugins/claude-skills/scientific-paper-translator-es/README.md) | Find scientific papers and translate permitted text, abstracts and summaries into Spanish, keeping citations, numbers and terms intact. |
| [বাংলা গবেষণা অনুবাদক](../../plugins/claude-skills/scientific-paper-translator-bn/README.md) | Find scientific papers and translate permitted text, abstracts and summaries into Bengali, keeping citations, numbers and terms intact. |
| [Mtafsiri wa Tafiti Kiswahili](../../plugins/claude-skills/scientific-paper-translator-sw/README.md) | Find scientific papers and translate permitted text, abstracts and summaries into Swahili, keeping citations, numbers and terms intact. |

## Historical records of slavery

| Plugin | What it does |
| --- | --- |
| [Slaveholder Records](../../plugins/claude-skills/slaveholder-records/README.md) | Trace a slaveholder, an enslaved person or a family across Maryland and Southern slavery records, with roles, dates and source links. Works through Claude's own web search. |
| [Slaveholder Records for Maryland](../../plugins/claude-skills/slaveholder-records-maryland/README.md) | Search Maryland slave schedules, manumissions and freedom certificates, and read each person's role with care. Works through Claude's own web search. |
| [Slaveholder Records for the American South](../../plugins/claude-skills/slaveholder-records-south/README.md) | Search Southern deeds, court petitions and newspaper notices on slavery, and read each person's role with care. Works through Claude's own web search. |

## Drafts and deposits

These work on local copies. They never change OSF or Archive.org.

| Plugin | What it does |
| --- | --- |
| [OSF Open Editor](../../plugins/claude-skills/osf-open-editor/README.md) | Preview, apply and undo edits to a local copy of OSF project, registration or preprint metadata before you make them on OSF. Never changes OSF itself. |
| [Editor & Publisher for Internet Archive](../../plugins/claude-skills/editor-publisher-for-internet-archive/README.md) | Prepare research files and metadata for an Internet Archive deposit, with a file inventory and SHA-256 checksums. You do the upload yourself. |

## Shared limits

Hosted plugins use the same services as the ChatGPT editions, so both draw on the same request limits. The regional and US university groups each share one site and can pause for a while after heavy use. The plugins from “Institutions and archives” on use no hosted service. They go straight to each source or work offline.

## Not available here

The five [Publishers](../../publishers/README.md) for OSF Preprints, OSF Registrations, Zenodo, Harvard Dataverse and Figshare stay in private beta until they pass their release gate and native tests. Boston College Dataverse is on hold.

Some ChatGPT editions use services that need a ChatGPT sign-in. The Claude editions replace those services as follows:

- CHOP, GSK, Monell, MSK cBioPortal, Regeneron, UC Berkeley research data, Wistar and the Internet Archive have a local lookup of their own.
- The New York Genome Center, Cold Spring Harbor Laboratory, Rockefeller and the three slavery record plugins are guides for Claude's web search.
- Methodical Paper Review reports findings in words, because scoring runs only in the ChatGPT edition.
- OSF Open Editor covers both ChatGPT editors and works on a local practice copy.

## Maintain

Edit `scripts/claude_ports.json`, then run `python3 scripts/claude_ports.py` and `python3 scripts/marketplace.py`. Also run both after changing `addons/science-finders`, `institutional-finders` or the university runtime.

An entry with a `builder` gets its source from that folder: `profiles.tsv` or `queue_profiles.tsv` in `university`, or `profiles.json` in `institutional-finders`. For a new repository, add its row there first. A DataCite account ID as the source also needs its landing-page host in `REPOSITORIES` in the [university runtime](../../plugins/finder-for-university-repositories/runtime.py), followed by `python3 scripts/r1_repositories.py`.

The plugins from “Institutions and archives” on are edited in place, in `plugins/finder-for-*` and `plugins/claude-skills`. Shared code lives in `scripts/finders` and in the first skill that `scripts/sync_finders.py` lists. After a change, run `python3 -B scripts/sync_finders.py` and `python3 scripts/marketplace.py`.

The marketplace edition of Open Scholarship Finders, in `claude/open-scholarship-finders-scripts`, is a copy, so change the single plugins first. Then run `python3 scripts/claude_bundle.py` and `python3 scripts/marketplace.py`. `scripts/claude_bundle.json` holds its sources, skill descriptions and version. A source in `scriptsOnly` is not in the edition without scripts. A plugin that this one does not cover goes into `leftOut`, with the reason. People who installed it get an update only after `version` is raised there.

The edition for Anthropic's directory is in `plugins/open-scholarship-finders`. Its skills are written by hand. Its lists, language guides and manifest come from the edition with scripts. After a change to either, run `python3 scripts/claude_directory_plugin.py`. That folder takes only Markdown and JSON, next to the license, with less than 500 KiB of text. Anthropic's directory takes no scripts from a personal account, and it refused version 0.4.0 over images that it cannot check. So this edition has no icon, image or font, and no text that names such a file. The script and `tests/test_claude_directory_plugin.py` check this. Its version is `directoryVersion` in the same file, and the directory shows an update only after it is raised.

Study Ledger is packaged by `scripts/study_ledger.py`, and the standalone campus plugins by `scripts/r1_campuses.py`. Links, setup steps and troubleshooting that every guide shares are in `scripts/listing.py`. At the end, run `python3 -B scripts/check_requirements.py`. It names every plugin that misses a requirement or changed without a new version.

Apart from the directory edition of Open Scholarship Finders, these editions have owl icons from the [Claude icon set](../../marketing/finder-logos/README.md#claude-plugin-icons). The hosted ones do not yet have the Claude-specific measured routes that the [analytics release gate](../../analytics/RELEASE_GATE.md) asks for. The local ones send no usage data. None of them are Anthropic directory listings. On 30 December 2026 the directory listed one of our plugins, the hosted [Finder for Zenodo](../../claude-directory/finder-for-zenodo/README.md). It is not in this marketplace.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
