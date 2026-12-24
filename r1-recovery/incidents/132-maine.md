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

Ask the library to open the search (SRU). The tool that we built for Tulane could then serve Maine too, with its own settings. A login that can only read would need more work: our tools run on each user's own computer and have no place for a password. A tool must leave out the campus newspaper, the yearbook and the archives, which are in the same collection. Never try to get around the login.

**Next step:** Ask the library, um.library.spc@maine.edu, to open the catalog's search for programs (SRU) to everyone, or to give us a login that can only read. If it can do neither, the project owner decides whether the data archive could stand for the university.

## Live check

- **23 December 2026, 19:59:58 UTC, one request.** We asked the data archive for its robots.txt. No answer.
- **23 December 2026, 21:01:30 UTC, one request.** We asked whether the catalog's search for library systems (SRU) is open, inside the university's collection. It needs a login. HTTP 401.

Every request, with its time, address and HTTP status: [receipts/132.json](../receipts/132.json). The text of the answers is not kept there.

Known public records:

- [How home and wild food procurement supports food security and well-being in the Northeastern US](https://maine.primo.exlibrisgroup.com/nde/fulldisplay?vid=01MAINE_INST:DigCol&docid=alma991048609824008681) (`10.60778/b2nq-sm23`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Specto, the University of Maine's institutional repository](https://maine.primo.exlibrisgroup.com/nde/collectionDiscovery?vid=01MAINE_INST:DigCol&collectionId=81521275480008681&lang=en) ([official](https://library.umaine.edu/new-institutional-repository/)) |
| Other source tried | [Maine Dataverse Network](https://dataverse.acg.maine.edu/dvn/) |
| Software | Specto: Ex Libris Alma, shown in the Primo VE catalog. Data archive: Dataverse Network 3.6. ([official](http://dataverse.acg.maine.edu/dvn/dv/eep)) |
| Search | `GET https://maine.alma.exlibrisgroup.com/view/sru/01MAINE_INST?version=1.2&operation=searchRetrieve&recordSchema=marcxml&maximumRecords=5&startRecord=1&query=alma.mms_memberOfDeep="81521275480008681" and alma.title all "wild food procurement"` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Pages and total | startRecord counts from 1. Total: numberOfRecords. |
| Exact record | `https://maine.alma.exlibrisgroup.com/view/sru/01MAINE_INST?version=1.2&operation=searchRetrieve&recordSchema=marcxml&maximumRecords=2&startRecord=1&query=alma.mms_id=={id}` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://maine.primo.exlibrisgroup.com/nde/fulldisplay?vid=01MAINE_INST:DigCol&docid=alma{id}` ([official](https://api.datacite.org/dois/10.60778/b2nq-sm23)) |
| Sign-in | required for the search |

- This is the search that we sent on 23 December 2026, shown without URL encoding. It answered HTTP 401: it needs a login.
- We have not tried the lookup here.

**Keeping to this university.** All campuses of the University of Maine System share one library code, 01MAINE_INST. So a tool must ask only for the University of Maine's own collection, number 81521275480008681. That collection also holds the campus newspaper, the yearbook and archives, which the tool must leave out.

**Other sources.** The university's research data archive, `dataverse.acg.maine.edu`, could be another source. It had about 113 studies in July 2025, and the newest one that we saw is from October 2021. It is free for the whole Maine research community, so a study there need not come from the University of Maine ([its page](https://acg.maine.edu/data-management/maine-dataverse-network)). The tracker also named the journal Maine Policy Review as a candidate ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)). It is one journal, not the repository. Its [policies](https://journals.maine.edu/mpr/policies) let programs index it. Its software, Open Journal Systems, usually offers programs a list of all records (OAI-PMH) and no search, so a tool would have to read the whole list first. We have not seen that list. In November the same host answered another project's script with a check for robots ([note](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/results/step12_contextes_notes.md#L94)). Our test environment cannot reach it, and we sent nothing there. The project also has a [Finder that reads OpenAlex, an outside index, for the repository that closed in June 2026](../../plugins/r1-repositories/finder-for-umaine-digitalcommons/README.md). It is not counted as a pass.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login, as this one does. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. A tool must not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- The catalog website can show guests a CAPTCHA. Do not try to pass or avoid it. ([official](https://knowledge.exlibrisgroup.com/Primo/Release_Notes/002Primo_VE/2026/010Primo_VE_2026_Release_Notes?mon=All))
- The data archive: the robots file shipped with its software closes the whole site. We could not read Maine's own file. ([usual for this software, not confirmed here](https://github.com/IQSS/dvn/blob/6a9cb81cd9e00d61033a48b2ead4c140b3559906/tools/installer/dvninstall/robots.txt))
- The journal Maine Policy Review lets readers "crawl them for indexing". ([official](https://journals.maine.edu/mpr/policies))
- On 22 November 2026 the same host answered an outside project's script with a check for robots, for a file of another journal ([date](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/scripts/step12_contextes_fetch.py#L42-L44)). We do not know whether that covers this journal. ([outside source](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/results/step12_contextes_notes.md#L94))

## Still open

- Would the library open the search to everyone? A login that can only read would need more work, because our tools have no place for a password.
- Which part of the collection holds theses and papers? It also holds the campus newspaper, the yearbook and archives ([library page](https://library.umaine.edu/new-institutional-repository/)).
- Does the data archive still run, and may it stand for the university? Its team is at um.arcsim@maine.edu.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
