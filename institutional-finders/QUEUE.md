# Open Scholarship — 22 institutional Finder products

Owner-approved scope, December 20, 2026. Each row is a **separate** independently branded Finder product, not an official university integration. Maintain existing science-institution and general-repository queues; append this collection without losing existing work.

| # | Institution | Repository (owner wording) | Product ID | Implementation route |
|---:|---|---|---|---|
| 1 | MIT | MIT Open Scholarship | finder-for-mit-open-scholarship | Repository-specific discovery; confirm DSpace scope |
| 2 | Stanford | Stanford Digital Repository | finder-for-stanford-digital-repository | Confirm public PURL/catalog scope |
| 3 | Caltech | CaltechDATA | finder-for-caltechdata | Draft: InvenioRDM public record API |
| 4 | Northwestern | Prism | finder-for-northwestern-prism | Confirm repository API and terms |
| 5 | Yale | Yale Dataverse | finder-for-yale-dataverse | Draft: institutional Dataverse API |
| 6 | Johns Hopkins | Research Data Repository | finder-for-johns-hopkins-research-data | Confirm current public API and DOI scope |
| 7 | UC Berkeley | Research Data | finder-for-uc-berkeley-research-data | Verify institution-scoped Dryad records; no unscoped duplication |
| 8 | UCLA | UCLA Dataverse | finder-for-ucla-dataverse | Draft: institutional Dataverse API |
| 9 | Oxford | ORA | finder-for-oxford-ora | Confirm institutional repository index/API |
| 10 | Cambridge | Apollo | finder-for-cambridge-apollo | Confirm public repository endpoint |
| 11 | Princeton | Princeton Data Commons | finder-for-princeton-data-commons | Confirm current PDC endpoint; not legacy DataSpace |
| 12 | ETH Zurich | Research Collection | finder-for-eth-zurich-research-collection | Confirm public index and terms |
| 13 | EPFL | Infoscience | finder-for-epfl-infoscience | Confirm repository API/version |
| 14 | CERN | CERN Institutional Repository | finder-for-cern-institutional-repository | Confirm target collection; separate from Zenodo |
| 15 | Carnegie Mellon | KiltHub | finder-for-carnegie-mellon-kilthub | Confirm institutional Figshare scope |
| 16 | Monash | Bridges | finder-for-monash-bridges | Confirm institutional Figshare scope |
| 17 | University College London | Research Data Repository | finder-for-ucl-research-data-repository | Confirm institutional Figshare scope |
| 18 | University of Edinburgh | DataShare | finder-for-edinburgh-datashare | Confirm public repository endpoint |
| 19 | University of Michigan | Deep Blue | finder-for-michigan-deep-blue | Clarify Deep Blue Documents and Data within product |
| 20 | Cornell | eCommons | finder-for-cornell-ecommons | Confirm public repository endpoint |
| 21 | Penn | ScholarlyCommons | finder-for-penn-scholarlycommons | Confirm current public repository endpoint |
| 22 | Temple | TUScholarShare | finder-for-temple-tuscholarshare | Confirm public repository endpoint |

## Release requirements

- John Tordoff publisher; free access; all eligible countries; independent Open Scholarship identity, dark/light assets, GitHub Issues support, MIT code license.
- Shared read-only public metadata runtime with institution-level scopes, no private records, downloads, writes, credentials, query retention or fabricated citations.
- Each product gets independent metadata, search and record lookup, documentation, exact live public-record evidence, native platform verification and analytics gate. Editing remains disabled until separately authorized and safely tested.
- First implementation candidates: CaltechDATA, Yale Dataverse, UCLA Dataverse. Remaining 19 require API and scope validation; a candidate is not a release.
- Public directory review and deployment are separate from local source development. No spending.

Official evidence for first candidates: https://software.library.caltech.edu/caltechdata_api/ ; https://data.caltech.edu/records/872we-3hn80 ; https://researchdata.yale.edu/yale-dataverse-quick-start-guide ; https://www.library.ucla.edu/help/services-resources/ucla-dataverse/ ; https://guides.dataverse.org/en/latest/api/native-api.html .

