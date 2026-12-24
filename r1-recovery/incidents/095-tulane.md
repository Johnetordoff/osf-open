# 095 · Tulane University

**Search and lookup work, and a person confirmed the title.** On 24 December 2026, one run searched the Theses and Dissertations Archive, found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: this kind of library catalog builds its record pages in the browser, so a program is not expected to find a title there. The library's viewer page, which we opened, held none. Our program did not open the record page. John Tordoff opened it on 24 December 2026 and the title matched. The tool covers graduate theses and dissertations, not Tulane's other digital collections.

## What failed

- **No request to this repository was on record before 23 December 2026.** A draft on another branch stopped because two values that the catalog website's search needs, `tab` and `scope`, were not known ([draft](https://github.com/Johnetordoff/osf-open/blob/fb04291e8fe11d61d67793a735971594f5fcf660/institutional-finders/unqualified.json)).

## Root cause

Tulane closed its old site, which had an open harvesting feed, in July 2024. The collections are now in its library catalog. The project's draft aimed at the catalog's website, and two values were missing, so it never sent a request. The catalog's own search for programs (SRU) had not been tried. We found no Tulane page that mentions it, but it is open.

Confidence: high. Confirmed on 23 December 2026: the search answered without a login.

## Correction

The tool searches the Theses and Dissertations Archive through the library catalog's open search (SRU). Every request names that collection by its number, 81432617840006326. Tulane's [graduate school pages](https://catalog.tulane.edu/graduate-degrees-professional-programs/graduate-postdoctoral-studies/policies/) link to it by the same number.

Built: `tulane_theses_direct_search` and `tulane_theses_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The title is confirmed. The project owner decides whether that completes the check. The owner also says whether theses alone count. Ask Tulane's digital collections team, digital@tulane.edu, whether they welcome the tool, before a release.

## Live check

- **23 December 2026, 21:01:10 UTC, one request.** We asked whether the catalog's search for library systems (SRU) is open, inside the theses collection. It is. HTTP 200.
- **23 December 2026, 21:03:23 UTC, one request.** We opened the library's viewer page for the known thesis. It held no title. A script fills it in. HTTP 200.
- **23 December 2026, 21:11:44 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the tool has changed: it waits 10 seconds between requests, and it reads the catalog's answers in a new way. The requests are the same.
- **23 December 2026, 22:02:00 UTC, one request.** We read the server's robots.txt. It leaves the search open and asks for 10 seconds between requests. HTTP 200.
- **23 December 2026, 23:15:32 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then one detail has changed: a stray control character in a record no longer hides the whole answer. The requests are the same.
- **24 December 2026, 00:15:33 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 01:51:02 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.
- **24 December 2026, 03:51:41 UTC, no pass.** 3 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "Symbolic powers of ideals: From interpolation to rational extensions".

Every request, with its time, address and HTTP status: [receipts/095.json](../receipts/095.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://library.search.tulane.edu/discovery/fulldisplay?context=L&vid=01TUL_INST:Tulane&docid=alma9945843276606326) and compares its title with "Symbolic powers of ideals: From interpolation to rational extensions".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Symbolic powers of ideals: From interpolation to rational extensions](https://library.search.tulane.edu/discovery/fulldisplay?context=L&vid=01TUL_INST:Tulane&docid=alma9945843276606326), with the search "symbolic powers ideals"
- [On the Automorphism Group of Certain Types of Compact Semigroups](https://library.search.tulane.edu/discovery/fulldisplay?context=L&vid=01TUL_INST:Tulane&docid=alma9945513014506326), with the search "automorphism group compact semigroups"

## Repository and search

| | |
| --- | --- |
| Official repository | [Tulane University Digital Collections](https://library.search.tulane.edu/discovery/collectionDiscovery?vid=01TUL_INST:Tulane) ([official](https://libguides.tulane.edu/digital_accessibility/TUL_libraries)) |
| Software | Ex Libris Alma Digital, shown in the Primo VE catalog ([official](https://library.tulane.edu/news/tulane-university-libraries-elevates-digital-access-alma-digital-platform)) |
| Search | `GET https://tulane.alma.exlibrisgroup.com/view/sru/01TUL_INST?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=5&query=alma.mms_memberOfDeep%3D%2281432617840006326%22%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.all_for_ui%20all%20%22symbolic%20powers%20ideals%22` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Exact record | `GET https://tulane.alma.exlibrisgroup.com/view/sru/01TUL_INST?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=2&query=alma.mms_memberOfDeep%3D%2281432617840006326%22%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.mms_id%3D%3D9945843276606326` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://library.search.tulane.edu/discovery/fulldisplay?context=L&vid=01TUL_INST:Tulane&docid=alma{id}` (put together by us, and not opened yet) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** The catalog covers everything that the library owns. Every request names the library's own collection of this university's theses. A lookup succeeds only if that collection holds the record, the library shows it to the public, and it has the number that was asked for.

**Other sources.** The Louisiana Digital Library copies Tulane's records. The tracker accepts it as an alternative only if a scholarly collection that Tulane owns and a permitted interface are verified ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912532027)). Neither is verified yet. The university's journals are a separate service. We used neither.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- This server's robots.txt closes `/primaws`, `/discovery/search` and `/nde/search` to all programs and asks for 10 seconds between requests. The tool uses `/view/sru`, which stays open, and now keeps that pause. We read the file on 23 December 2026 at 22:02 UTC, after the first live check, whose requests were 3 seconds apart. It also closes the whole server to ten named crawlers, such as GPTBot. ([official](https://tulane.alma.exlibrisgroup.com/robots.txt))
- The library gives out whole collections of catalog entries on request, and shows one entry at a time to everyone through its "Staff View" link. ([official](https://libguides.tulane.edu/digital_collections/data))
- The full text of a graduate thesis can stay closed for 6 or 12 months. The tool shows only the entry and its link. ([official](https://libguides.tulane.edu/digital_policy/ETD))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- The catalog website can show guests a CAPTCHA. Do not try to pass or avoid it. ([official](https://knowledge.exlibrisgroup.com/Primo/Release_Notes/002Primo_VE/2026/010Primo_VE_2026_Release_Notes?mon=All))

## Still open

- Does the library welcome a small public search tool here? The supplier describes this search as a service for other library systems. We have not asked.
- Should the tool also cover the senior theses? They are a separate collection, and we do not know its number.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
