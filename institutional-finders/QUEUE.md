# Open Scholarship — 22 institutional Finder products

Owner-approved scope, December 20, 2026. Each row is a **separate** independently branded Finder product, not an official university integration. Maintain existing science-institution and general-repository queues; append this collection without losing existing work.

| # | Institution | Repository (owner wording) | Product ID | Implementation route |
|---:|---|---|---|---|
| 1 | MIT | MIT Open Scholarship | finder-for-mit-dspace | Existing private MIT DSpace Finder; reconcile Open Scholarship scope |
| 2 | Stanford | Stanford Digital Repository | finder-for-stanford-digital-repository | Existing OpenAlex-indexed offline candidate; qualify |
| 3 | Caltech | CaltechDATA | finder-for-caltechdata | Existing indexed candidate; direct InvenioRDM adapter upgrade draft |
| 4 | Northwestern | Prism | finder-for-northwestern-prism | Confirm repository API and terms |
| 5 | Yale | Yale Dataverse | finder-for-yale-dataverse | Draft: institutional Dataverse API |
| 6 | Johns Hopkins | Research Data Repository | finder-for-johns-hopkins-research-data | Confirm current public API and DOI scope |
| 7 | UC Berkeley | Research Data | finder-for-uc-berkeley-research-data | Verify institution-scoped Dryad records; no unscoped duplication |
| 8 | UCLA | UCLA Dataverse | finder-for-ucla-dataverse | Draft: institutional Dataverse API |
| 9 | Oxford | ORA | finder-for-oxford-ora | Existing indexed offline candidate; qualify |
| 10 | Cambridge | Apollo | finder-for-cambridge-apollo | Existing indexed offline candidate; qualify |
| 11 | Princeton | Princeton Data Commons | finder-for-princeton-data-commons | Confirm current PDC endpoint; not legacy DataSpace |
| 12 | ETH Zurich | Research Collection | finder-for-eth-zurich-research-collection | Existing indexed offline candidate; qualify |
| 13 | EPFL | Infoscience | finder-for-epfl-infoscience | Confirm repository API/version |
| 14 | CERN | CERN Institutional Repository | finder-for-cern-institutional-repository | Confirm target collection; separate from Zenodo |
| 15 | Carnegie Mellon | KiltHub | finder-for-carnegie-mellon-kilthub | Confirm institutional Figshare scope |
| 16 | Monash | Bridges | finder-for-monash-bridges | Confirm institutional Figshare scope |
| 17 | University College London | Research Data Repository | finder-for-ucl-research-data-repository | Confirm institutional Figshare scope |
| 18 | University of Edinburgh | DataShare | finder-for-edinburgh-datashare | Existing indexed offline candidate; qualify |
| 19 | University of Michigan | Deep Blue | finder-for-michigan-deep-blue | Clarify Deep Blue Documents and Data within product |
| 20 | Cornell | eCommons | finder-for-cornell-ecommons | Confirm public repository endpoint |
| 21 | Penn | ScholarlyCommons | finder-for-penn-scholarlycommons | Existing indexed offline candidate; qualify |
| 22 | Temple | TUScholarShare | finder-for-temple-scholarshare | Existing private Temple Finder; retain identity |

## Release requirements

- John Tordoff publisher; free access; all eligible countries; independent Open Scholarship identity, dark/light assets, GitHub Issues support, MIT code license.
- Shared read-only public metadata runtime with institution-level scopes, no private records, downloads, writes, credentials, query retention or fabricated citations.
- Each product gets independent metadata, search and record lookup, documentation, exact live public-record evidence, native platform verification and analytics gate. Editing remains disabled until separately authorized and safely tested.
- First direct API implementation cohort: CaltechDATA (upgrade to existing candidate), Yale Dataverse, UCLA Dataverse. Preserve prior indexed candidates and private builds, qualify all remaining records; a candidate is not a release.
- Public directory review and deployment are separate from local source development. No spending.

Official evidence for first candidates: https://software.library.caltech.edu/caltechdata_api/ ; https://data.caltech.edu/records/872we-3hn80 ; https://researchdata.yale.edu/yale-dataverse-quick-start-guide ; https://www.library.ucla.edu/help/services-resources/ucla-dataverse/ ; https://guides.dataverse.org/en/latest/api/native-api.html .

## Reconciliation with earlier university wave

Prior source: https://github.com/Johnetordoff/osf-open/pull/79 at cf3e69eff3415fe4bc3f6ca01c6402a007fb9a40, university/profiles.tsv. Nine requested entries overlap: MIT and Temple (existing private builds according to the saved factory checkpoint), Stanford, CaltechDATA, Oxford, Cambridge, ETH Zurich, Edinburgh and Penn (offline indexed candidates). Preserve canonical slugs and private identities; Caltech direct API is an adapter upgrade, not an additional product. Three direct API development candidates generated locally and tested with synthetic MCP fixtures in draft PR #84; no live API pass or public release. Thirteen requested names do not overlap that earlier TSV; verify additional existing names before creating account plugins.
