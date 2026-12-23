# 022 · Drexel University

**Not built yet: needs one live look.** Drexel's repository has a public harvesting feed but no open keyword search. The feed must be asked for one named set, and that name is not published. One known record would show it.

## What failed

- **20 December 2026, 06:37:28 UTC: no search found.** `GET https://researchdiscovery.drexel.edu/view/google/siteindex.xml` answered HTTP 200 with a site map ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). A site map lists links. It cannot be searched.
- The library's harvesting feed, on another address, was never tried.

## Root cause

The check read only the website's site map, which cannot be searched. The library's harvesting feed is on a separate address and was never tried.

Confidence: high. To confirm: The feed returns the known thesis and names its set.

## Correction

Use the documented feed instead of the site map. Read one known record to learn the name of its set. Then read recent records of that set, a page at a time, and match title and author words ourselves. The tool must say that it covers recent records only. Never read the whole feed.

**Next step:** One record from the feed, then the tool, then the live check.

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records:

- [MXenes: a new family of two-dimensional materials and its application as electrodes for Li-ion batteries](https://researchdiscovery.drexel.edu/esploro/outputs/doctoral/MXenes/991014632679004721) (`10.17918/etd-4526`)
- [Fused deposition of ceramics: a comprehensive experimental, analytical and computational study of material behavior, fabrication process and equipment design](https://researchdiscovery.drexel.edu/esploro/outputs/doctoral/Fused-deposition-of-ceramics/991014632507704721) (`10.17918/etd-22`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Drexel Research Discovery](https://researchdiscovery.drexel.edu/) ([official](https://libguides.library.drexel.edu/researchDiscovery)) |
| Software | Ex Libris Esploro, a hosted service. No version is published. ([official](https://library.drexel.edu/improvingdiscoverability)) |
| Search | `GET https://drexel.alma.exlibrisgroup.com/view/oai/01DRXU_INST/request?verb=ListRecords&metadataPrefix=oai_dc&set={set}&from={from}&until={until}` ([outside source](https://opendoar.ac.uk/repository/11161)) |
| Pages and total | resumptionToken; the library sets the page size, up to 900 records. Total: completeListSize on the resumptionToken, if it is sent; not confirmed. |
| Exact record | `https://drexel.alma.exlibrisgroup.com/view/oai/01DRXU_INST/request?verb=GetRecord&metadataPrefix=oai_dc&identifier=oai:alma.01DRXU_INST:{id}` ([outside source](https://api.openalex.org/sources/S7407064447)) |
| Public page | `https://researchdiscovery.drexel.edu/esploro/outputs/{type}/{slug}/{mmsId}` ([outside source](https://api.openalex.org/works/doi:10.17918/etd-4526)) |
| Sign-in | none |

- Ex Libris documents this feed. It needs no key, but each library must switch it on. OpenDOAR and COAR list Drexel's address, and OpenAlex holds ids from it into 2026. It has no keyword search: the tool must read pages and match title words itself. The set name is not known yet; the lookup below or ListSets should show it. The website's own /esplorows/ search is undocumented and the Assets API needs Drexel's key, so use neither. No Alma SRU was found.
- The ids come from OpenAlex, which harvests this feed. Another project's public code calls list_records and get_record on this same address with oai_dc. The record header should also give the set name and date that the search needs.

**Keeping to this university.** 01DRXU_INST belongs to Drexel alone, so no campus filter is needed. The same feed also carries library sets that are not research: legacycenter_all_mods, legacycenter_all_mods_enriched, legacycenter_inhor_dc and PALCI_RESHARE. Search only the research set. For search and lookup, keep a record only if its id starts with oai:alma.01DRXU_INST: and its link is on researchdiscovery.drexel.edu/esploro/outputs/.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- The library can open the feed to everyone or limit it to chosen IP ranges. Which one Drexel chose is not stated, but public harvesters read it in 2026. ([official](https://knowledge.ag-software.clarivate.com/alma/en-us/Product_Documentation/Integrations_with_External_Systems/Setting_Up_OAI_Integration.html))
- "Esploro requires that a setSpec is always provided when harvesting records from a customer's repository" (Altmetric). ([outside source](https://updates.altmetric.com/announcements/oai-pmh-support-for-dspace-esploro-diva-and-haplo))
- A public log of 30 November 2026 records that robots.txt closed the /view/delivery/ file addresses to a script and allowed the /esploro/outputs/ record pages. Do not fetch files. ([outside source](https://github.com/johanna-einsiedler/genai-at-work/blob/95f0b064020e4acea0e1e2822a2cd4423f743c6f/screening/abstract/T3/pdfs/fetch_log.csv))
- Ex Libris developer terms forbid "any automated system, including without limitation 'robots,' 'crawlers,' 'scrapers' or 'spiders'" on the developer site and its APIs. Whether that reaches a library's public feed is not stated. ([official](https://developers.exlibrisgroup.com/about/terms/))
- Drexel's own terms, rate limits and the text of robots.txt were not found. ([not found](https://researchdiscovery.drexel.edu/))

## Still open

- Which set holds the research outputs and theses?
- Is the feed open to every client?
- Does the record page show its title without running scripts?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
