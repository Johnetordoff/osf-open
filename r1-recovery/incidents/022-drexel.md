# 022 · Drexel University

**Built, not checked live.** The tool for the collection of Drexel theses in the library catalog is built and passes its offline tests. The live check has not run yet. The tool covers theses and dissertations, not the articles and data in Drexel Research Discovery.

## What failed

- **20 December 2026, 06:37:28 UTC: no search found.** `GET https://researchdiscovery.drexel.edu/view/google/siteindex.xml` answered HTTP 200 with a site map ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). A site map lists links. It cannot be searched. The log does not print the address. [The script](https://github.com/Johnetordoff/osf-open/blob/59a4844489bc993d5b90f199d60f4c5c838ae639/institutional-finders/r1_openaire_probe.py) builds it. It ran on a GitHub cloud machine and named itself `IndependentResearchFinderQA/0.1`.
- **23 December, 19:59 to 20:01 UTC: no search of the repository's own entries.** We sent five requests to the library's server, and all answered HTTP 200. The harvesting feed returned a known thesis by its ID. The open search (SRU) found library books for "MXenes batteries", but not that thesis: the repository's own entry for it has no title there.

## Root cause

The check of 20 December read only the website's site map, which cannot be searched. The repository's website offers programs a feed that lists records, but we found no keyword search. The library catalog runs on the same system, and it has one (SRU). There the library keeps Drexel's theses as a collection of its own, with full entries.

Confidence: high. Confirmed on 23 December 2026: a search by title words found a thesis of 2015.

## Correction

The tool searches the collection "Drexel Electronic Theses, Dissertations, and Graduate Projects" through the library catalog's open search (SRU). The collection's number, 61152559660004721, stands in the catalog entries themselves. A thesis has two entries: one in the catalog, which the search finds, and one in the repository, which it does not. So the tool links to the catalog page.

**Next step:** Ask Drexel Libraries, libsystems@drexel.edu, whether they welcome the tool, before a release.

## Live check

- **23 December 2026, 19:59:55 UTC, one look.** Read one known record to learn the name of its set. HTTP 200.
- **23 December 2026, 20:00:50 UTC, one look.** Ask whether the library offers the documented SRU search. HTTP 200.
- **23 December 2026, 20:01:10 UTC, one look.** See whether the SRU search covers the research repository. HTTP 200.
- **23 December 2026, 20:01:17 UTC, one look.** See whether the SRU service holds the known thesis, by its exact ID. HTTP 200.
- **23 December 2026, 20:01:33 UTC, one look.** See whether title words find the known thesis, and what its Dublin Core view holds. HTTP 200.
- **23 December 2026, 20:59:58 UTC, one look.** Read what the feed's site asks of programs. HTTP 200.
- **23 December 2026, 21:00:53 UTC, one look.** See whether a search by title words alone finds a known thesis. HTTP 200.
- **23 December 2026, 21:01:59 UTC, one look.** See whether the catalog entry of a known thesis links to the repository. HTTP 200.
- **23 December 2026, 21:02:58 UTC, one look.** Test the search that the tool would send: keywords inside the library's collection of Drexel theses. HTTP 200.

Every request and answer: [receipts/022.json](../receipts/022.json).

Known public records:

- [MXenes a new family of two-dimensional materials and its application as electrodes for Li-ion batteries](https://researchdiscovery.drexel.edu/esploro/outputs/doctoral/MXenes/991014632679004721) (`10.17918/etd-4526`, feed ID `oai:alma.01DRXU_INST:11321467790004721`)
- [Fused deposition of ceramics: a comprehensive experimental, analytical and computational study of material behavior, fabrication process and equipment design](https://researchdiscovery.drexel.edu/esploro/outputs/doctoral/Fused-deposition-of-ceramics/991014632507704721) (`10.17918/etd-22`, feed ID `oai:alma.01DRXU_INST:11321414060004721`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Drexel Research Discovery](https://researchdiscovery.drexel.edu/) ([official](https://libguides.library.drexel.edu/researchDiscovery)) |
| Software | Repository: Ex Libris Esploro. Catalog, which the tool searches: Ex Libris Alma. ([official](https://library.drexel.edu/improvingdiscoverability)) |
| Search | `GET https://drexel.alma.exlibrisgroup.com/view/sru/01DRXU_INST` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Pages and total | startRecord counts from 1. Total: numberOfRecords. |
| Exact record | `https://drexel.alma.exlibrisgroup.com/view/sru/01DRXU_INST` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma{id}` ([outside source](https://github.com/DrexelTriangle/Scalene)) |
| Sign-in | none |


**Keeping to this university.** 01DRXU_INST belongs to Drexel alone, so no campus filter is needed. The feed also carries library sets that are not research: legacycenter_all_mods, legacycenter_all_mods_enriched, legacycenter_inhor_dc and PALCI_RESHARE. Use only the set drexelpublished. For a list and for a lookup, keep a record only if its setSpec is drexelpublished, its id starts with oai:alma.01DRXU_INST: and its link is on researchdiscovery.drexel.edu/esploro/outputs/.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- robots.txt on this server closes `/primaws`, `/discovery/search` and `/nde/search`, which the tool does not use. It asks for 10 seconds between requests, and the tool keeps to that. We read it on 23 December 2026. ([official](https://drexel.alma.exlibrisgroup.com/robots.txt))
- The repository also has a harvesting feed (OAI-PMH). It lists records and cannot search, so the tool does not use it. ([official](https://developers.exlibrisgroup.com/esploro/integrations/oai/))
- A public log of 30 November 2026 records that robots.txt of the repository's website closed its file addresses, `/view/delivery/`, to a script. Do not fetch files. ([outside source](https://github.com/johanna-einsiedler/genai-at-work/blob/95f0b064020e4acea0e1e2822a2cd4423f743c6f/screening/abstract/T3/pdfs/fetch_log.csv))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))

## Still open

- Does the library welcome a small public search tool here? The supplier describes this search as a service for other library systems. We have not asked.
- Does the library still add new theses to this collection? The one that we saw is from 2015.
- May the theses stand for the repository? It also lists articles and data, which this tool does not find.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
