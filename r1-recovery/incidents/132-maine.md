# 132 · University of Maine

**Blocked: the library's search needs a login.** Specto has been the university's repository since June 2026. It is part of the library catalog. The catalog's search for programs answered our one request with HTTP 401, so it needs a login. No tool was built.

## What failed

- **No request to the repository, Specto, was on record before 23 December 2026.** A draft on another branch stopped because two values that the catalog website's search needs, `tab` and `scope`, were not known ([draft](https://github.com/Johnetordoff/osf-open/blob/fb04291e8fe11d61d67793a735971594f5fcf660/institutional-finders/unqualified.json)).
- **23 December, 19:59:58 UTC: no answer from the data archive.** We asked `dataverse.acg.maine.edu` for its robots.txt. Nothing came back within 30 seconds.
- **23 December, 21:01:30 UTC: a login is needed.** We asked the library catalog's search for programs (SRU) for items of the repository's collection. It answered HTTP 401.

## Root cause

The old repository, DigitalCommons@UMaine, closed in June 2026. Its successor, Specto, is part of the library catalog. The catalog has a search for programs (SRU), but the library keeps it behind a login. The university's older data archive did not answer at all, and the reason is not known.

Confidence: high. Confirmed on 23 December 2026: the search answered HTTP 401.

## Correction

Ask the library to open the search (SRU), or for a login that can only read. The tool that we built for Tulane then fits Maine too, with its own settings. It must leave out the campus newspaper, the yearbook and the archives, which are in the same collection. Never try to get around the login.

**Next step:** Ask the library, um.library.spc@maine.edu. The project owner decides whether the data archive could stand for the university instead.

## Live check

- **23 December 2026, 19:59:58 UTC, one look.** Read the site's rules for programs before anything else. No answer.
- **23 December 2026, 21:01:30 UTC, one look.** Ask whether the library's documented SRU search is open, inside the university's collection. HTTP 401.

Every request and answer: [receipts/132.json](../receipts/132.json).

Known public records:

- [How home and wild food procurement supports food security and well-being in the Northeastern US](https://maine.primo.exlibrisgroup.com/nde/fulldisplay?vid=01MAINE_INST:DigCol&docid=alma991048609824008681) (`10.60778/b2nq-sm23`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Specto, the University of Maine's institutional repository](https://maine.primo.exlibrisgroup.com/nde/collectionDiscovery?vid=01MAINE_INST:DigCol&collectionId=81521275480008681&lang=en) ([official](https://library.umaine.edu/new-institutional-repository/)) |
| Other source tried | [Maine Dataverse Network](https://dataverse.acg.maine.edu/dvn/) |
| Software | Specto: Ex Libris Alma, shown in the Primo VE catalog. Data archive: Dataverse Network 3.6. ([official](http://dataverse.acg.maine.edu/dvn/dv/eep)) |
| Search | `GET https://maine.alma.exlibrisgroup.com/view/sru/01MAINE_INST` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Pages and total | startRecord counts from 1. Total: numberOfRecords. |
| Exact record | `https://maine.alma.exlibrisgroup.com/view/sru/01MAINE_INST` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://maine.primo.exlibrisgroup.com/nde/fulldisplay?vid=01MAINE_INST:DigCol&docid=alma{id}` ([official](https://api.datacite.org/dois/10.60778/b2nq-sm23)) |
| Sign-in | required for the search |

- On 23 December 2026 it answered HTTP 401: it needs a login.

**Keeping to this university.** All campuses of the University of Maine System share one library code, 01MAINE_INST. So a tool must ask only for the University of Maine's own collection, number 81521275480008681. That collection also holds the campus newspaper, the yearbook and archives, which the tool must leave out.

**Other sources.** The university's research data archive, `dataverse.acg.maine.edu`, could be another source. It had about 113 studies in July 2025, and the newest one that we saw is from October 2021. The tracker also named the journal Maine Policy Review as a candidate ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)). We sent nothing there.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login, as this one does. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- The catalog website can show guests a CAPTCHA. Do not try to pass or avoid it. ([official](https://knowledge.exlibrisgroup.com/Primo/Release_Notes/002Primo_VE/2026/010Primo_VE_2026_Release_Notes?mon=All))
- The data archive: the robots file shipped with its software closes the whole site. We could not read Maine's own file. ([usual for this software, not confirmed here](https://github.com/IQSS/dvn/blob/6a9cb81cd9e00d61033a48b2ead4c140b3559906/tools/installer/dvninstall/robots.txt))
- The journal Maine Policy Review lets readers "crawl them for indexing". Its host met another project's script with a check for robots on 22 November 2026. ([official](https://journals.maine.edu/mpr/policies))

## Still open

- Would the library open the search to everyone, or give this project a login that can only read?
- Which part of the collection holds theses and papers? It also holds the campus newspaper, the yearbook and archives ([library page](https://library.umaine.edu/new-institutional-repository/)).
- Does the data archive still run, and may it stand for the university?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
