# Study Ledger institution directory

The December 21, 2026 snapshot covers the 187 campuses in the independent Open Scholarship Framework R1 Finder. All 187 have an author guidance route, including 30 scoped instructions that stand alone. 68 campuses have multiple choices. All 187 have Finder profile links. Other institutions are outside this snapshot.

The 265 destinations comprise 135 repository landing pages, 100 narrower collections and 30 additional author guidance routes. Of these 265, 187 have an author guide and 78 have only a landing page. A guide can describe library assistance, a thesis workflow, or a deposit request. It may cover fewer types of work than the whole repository. A collection can be limited to one school, work type, year or series. A shared host may serve several campuses. The 44 separate discovery links include pending sources, access holds and metadata services. Keep these out of the list of selectable publishing destinations.

A listing establishes no submission rights, partnership, price, supported API, current availability or acceptance. The destination controls authentication, permissions, embargoes and the submission process. Never send files, credentials or metadata automatically to a listed URL. The directory contains only public metadata. The generator makes zero network calls.

## Data and attribution

This adaptation combines campus IDs, names, aliases, places, profiles and source links from the [R1 Finder](https://r1-research-finder.johnetordoff.chatgpt.site/) with 56 additional institution-specific entries selected from the Open Scholarship Framework American Research Plugin. It separates discovery links, limits narrower listings to their named collections, classifies platforms where known and corrects several labels. Repository contents retain their respective terms.

The upstream American Research and University Finder directories credit P. Manghi et al., [OpenAIRE Graph v12.0.0](https://doi.org/10.5281/zenodo.23496168), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), along with [OpenAlex](https://openalex.org/), [ROR v2.17](https://doi.org/10.5281/zenodo.25205091) and [re3data](https://doi.org/10.17616/R3D) under CC0. Additional source information comes from [Dataverse](https://dataverse.org/installations/), the [DSpace registry](https://dspace.org/registry/), [University Finder](https://github.com/Johnetordoff/osf-open/tree/feature/university-repository-finders/university) and the institutions linked in the data. Retain attribution when redistributing.

## Maintenance

The static directory is a reviewed snapshot. Update the public directory first. Match institutions using three-digit campus IDs and complete HTTPS source URLs. Keep specialist collections separate. Keep access holds in `discovery`. Never use discovery records to populate a publishing menu. Berkeley Library Dataverse is discovery only. Berkeley authors have a separate eScholarship route.

Inspect each guide URL and its scope at the university or repository before adding a new entry. For a guide-only route, use the same URL for `url` and `guide`. Shared services may use one guide across multiple campuses. Derive the stable destination ID from the three-digit campus ID, a hyphen and the first 12 lowercase hexadecimal characters of the SHA-256 digest of the UTF-8 URL. If the address changes, retire the previous ID and ask users to reselect it. Preserve the ID as a string.

Retain the same published directory, labels, shared browser code, styles and attribution in each client. Run the directory validation and browser tests before promotion. An author guide is evidence of a route, not proof that a new account can deposit, or that the destination is free of charge. Never upload a document as a test.
