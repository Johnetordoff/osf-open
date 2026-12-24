# Finder for Zenodo

**Independent publisher:** John Tordoff, Open Scholarship Framework.

Finder for Zenodo is a read-only research discovery assistant for people who need to identify, inspect, compare, and cite public research records in Zenodo. This Claude directory candidate is version 1.1.2. It connects to the existing hosted Finder using Model Context Protocol over HTTPS. It neither installs nor executes local programs. The separate local research edition remains in the [repository](https://github.com/Johnetordoff/osf-open/tree/main/plugins/finder-for-zenodo); do not submit that folder as this directory edition.

## What you can do

Search for research software by name, datasets by topic, publications by title, or public work by contributor. Review the returned record titles, identifiers and source links. A search is a way to discover possible matches, not proof that a record answers a research question. Choose a relevant result and inspect its exact record to confirm identity before using it in a bibliography or reproducibility plan. Keep the original repository link next to any translated title or summary.

Zenodo often assigns a concept DOI to a family of releases and a separate DOI to each version. If reproducibility depends on the exact software or data release, use the version DOI for the release actually examined. Do not silently substitute the latest release for an earlier one. If the version is unclear, say so and ask the researcher to supply the exact version identifier.

## Hosted tool guide

| Task | Hosted tool | Input |
| --- | --- | --- |
| Find public research | search_zenodo | Public query; optional type, limit, page, sort, all_versions |
| Verify a candidate | inspect_zenodo_record | Exact record number, Zenodo record URL, or Zenodo DOI |
| Compare releases | compare_zenodo_records | Two exact record identifiers in the desired order |
| Prepare a citation | cite_zenodo_record | Exact identifier and APA, BibTeX or RIS format |

Inspection can report the version, DOI, license, access information and public file metadata when those fields are available. File names and reported checksums are metadata, not verification of the bytes or scientific contents. Comparison identifies changes in reported metadata and files; it does not download files, execute software, reproduce analyses or establish scientific validity. The citation tool formats published metadata and warns about missing DOI or authors. Verify citation details against the original repository before using them in a publication.

Example requests:

- Find up to three public Zenodo software records related to ecological modelling.
- Inspect this specific Zenodo release and distinguish its release DOI from its concept DOI.
- Compare these two exact releases in chronological order and identify reported file changes.
- Prepare a BibTeX citation for this exact record; flag missing fields.
- Create a small citation worksheet from the public metadata I already supplied, without connecting to Zenodo.

These are examples, not guaranteed search results. When a service is unavailable or indicates a cooldown, stop contacting it and retain the unresolved task. Do not repeatedly retry, switch endpoints to evade restrictions, or claim missing results indicate that no research exists.

## Offline and low connectivity

The bundled skill includes a manual citation and comparison workflow. If a connection is absent, work only from public references, notes or metadata the researcher supplies. Record the exact title as provided, contributor names, DOI, source link, stated release, retrieval date if known, reported license and uncertainty. Create a separate row for each release. Compare the provided fields side by side and explicitly mark missing or contradictory fields as unverified. A draft citation based on this material is provisional until the source is available. This workflow requires no external call and does not install software, maintain a local cache, or imply access to the live repository.

## Scope, privacy and support

Send only public search terms and public record identifiers to the hosted service. Do not include credentials, personal contact details, unpublished data, confidential project titles or sensitive research material. The Finder does not deposit or edit Zenodo records, authenticate to private deposits, download file contents, or publish research. Access and license labels are separate; check both before reusing a record. Processing and service measurement are governed by the hosted service's current privacy notice; anonymous traffic does not establish unique people or verified adoption.

- [Open Scholarship Framework](https://openscholarshipframework.org/)
- [Finder website and documentation](https://zenodo-finder.johnetordoff.chatgpt.site/)
- [Hosted privacy notice](https://zenodo-finder.johnetordoff.chatgpt.site/privacy)
- [Hosted terms](https://zenodo-finder.johnetordoff.chatgpt.site/terms)
- [Hosted support](https://zenodo-finder.johnetordoff.chatgpt.site/support)
- [Zenodo repository](https://zenodo.org/)
- [Zenodo documentation](https://help.zenodo.org/)

Finder for Zenodo is independently maintained. It is not an official Zenodo, CERN, OpenAIRE or Anthropic product or endorsement. The bundled MIT license separately covers the included plugin materials; the hosted terms apply to the service. This directory candidate requires actual Claude connection and review validation before it can be described as accepted or published.
