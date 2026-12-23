# 095 · Tulane University

**Blocked: needs the library's answer.** Tulane moved its collections into its library catalogue in 2024 and publishes no open search or harvesting address for them. No tool was built and no request was sent.

## What failed

- **No request to this repository is on record.** A draft on another branch stopped because no address for the search was known ([draft](https://github.com/Johnetordoff/osf-open/blob/fb04291e8fe11d61d67793a735971594f5fcf660/institutional-finders/unqualified.json)).

## Root cause

Tulane closed its old site, which had an open harvesting feed, in July 2024. The collections now appear only inside its library catalogue, and no open search or feed address is published.

Confidence: high. To confirm: Tulane says whether an open feed or search is switched on, and names the set.

## Correction

Ask Tulane's Digital Scholarship and Initiatives team whether OAI-PMH or SRU is switched on for the Digital Collections, and which set holds them. Do not use the catalogue website's own data address: its supplier calls it internal.

**Next step:** Tulane names an open address and set, then we build the tool and check it live.

## Live check

Not run. There is no supported search to test.

Known public records:

- [Louis Keppard Interview, 1961-01-19](https://library.search.tulane.edu/permalink/01TUL_INST/4h6sc4/alma9945523634906326) (`alma9945523634906326`)
- [Mike De Lay Interview, 1958-09-02](https://library.search.tulane.edu/permalink/01TUL_INST/4h6sc4/alma9945523639706326) (`alma9945523639706326`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Tulane University Digital Collections](https://library.search.tulane.edu/discovery/collectionDiscovery?vid=01TUL_INST:Tulane) ([official](https://libguides.tulane.edu/digital_accessibility/TUL_libraries)) |
| Software | Ex Libris Alma Digital, shown in the Primo VE catalogue ([official](https://library.tulane.edu/news/tulane-university-libraries-elevates-digital-access-alma-digital-platform)) |
| Search | `GET https://library.search.tulane.edu/view/sru/01TUL_INST?version=1.2&operation=searchRetrieve&query=alma.title={query}&startRecord={start}&maximumRecords={size}&recordSchema=mods` ([usual for this software, not confirmed here](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Pages and total | startRecord counts from 1; maximumRecords is at most 50. Total: numberOfRecords. |
| Exact record | `https://library.search.tulane.edu/view/sru/01TUL_INST?version=1.2&operation=searchRetrieve&query=alma.mms_id=={id}&recordSchema=mods` ([usual for this software, not confirmed here](https://knowledge.ag-software.clarivate.com/alma/en-us/Product_Documentation/Integrations_with_External_Systems/SRU_SRW_Search.html)) |
| Public page | `https://library.search.tulane.edu/discovery/fulldisplay?docid=alma{id}&vid=01TUL_INST:Tulane` ([outside source](https://github.com/TheDaniel166/TZ-Research/blob/f705da65e14883b5789f2a1cde4082b76b337ae3/tools/mop284_build_summary.py)) |
| Sign-in | not known |

- No working public search was found. This is Ex Libris's documented address form, but nothing shows it is on at Tulane, and it would cover the whole library catalogue. Alma OAI-PMH with a set for Digital Collections would fit better; no address or set name is published. The Primo Search API needs Tulane's key. The project's draft calls /primaws/rest/pub/pnxs, which Ex Libris calls an internal path.
- Works only if SRU is switched on. The library says each item page has a "Staff View" link to its MODS record, but the address behind that link is not published.

**Keeping to this university.** 01TUL_INST belongs to Tulane alone. But the view Tulane also lists the whole library catalogue and outside articles (scope MyInst_and_CI). Keep only records that have a digital copy in Alma Digital, or use an OAI-PMH set that Tulane makes for Digital Collections. Apply the same test to a looked-up record. Reject ids that start with cdi_, which are outside articles.

**Other sources.** Tulane's journals are a separate service. The Louisiana Digital Library copies Tulane's records, but it is an index, so a pass there would not count.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- "All users have direct access to MODS (metadata object description schema) via the "Staff View" link in the record for each item." For whole collections: "available upon request. Please contact Digital Scholarship and Initiatives". ([official](https://libguides.tulane.edu/digital_collections/data))
- Ex Libris calls /primaws/rest/pub an internal path. It is made for the website, not for outside programs. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- Primo VE limits how far guests can page, to "protect the system from automated attacks that manipulate the search-result navigation"; after that it asks for sign-in or a reCaptcha. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/020Primo_VE/Primo_VE_%28English%29/030Primo_VE_User_Interface/Search_Limitations))
- On 18 November 2026 a public log met a Cloudflare check on library.tulane.edu, the main library site. A record page on library.search.tulane.edu was read in the same browser session. ([outside source](https://github.com/TheDaniel166/TZ-Research/blob/f705da65e14883b5789f2a1cde4082b76b337ae3/tools/mop284_build_summary.py))
- Normal for the software: Primo VE makes a robots file that welcomes crawlers and links to a site map, siteindex.xml. A site map lists records but cannot search. ([usual for this software, not confirmed here](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/020Primo_VE/Primo_VE_%28English%29/110Publishing_for_Primo_VE/Configuring_Sitemap_Files_for_Primo_VE))
- A hint, not proof: on 30 October 2026 a public list of library catalogue servers dropped Tulane's Alma server (tulane.alma.exlibrisgroup.com, Z39.50, a separate service) because it "did not answer the panel's test". The list says nothing about SRU or OAI-PMH. ([outside source](https://github.com/PauloFBaldiFH/koha.nexus/blob/620735bbbfbb1260040d7960a7cb85bb771ce939/panel/kei_panel/data/z3950_direct.json))
- Tulane's own robots file and rate limits were not found. ([not found](https://library.search.tulane.edu/))

## Still open

- Is an open feed or search switched on? On which address, and for which set?
- Would the project owner accept the university's journals instead?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
