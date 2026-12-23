# 089 · UT Dallas

**Search and lookup work, not yet a pass.** On 23 December 2026, one run searched the collection "UT Dallas Theses and Dissertations", found a known record, read the same record by its ID and moved on by one page. The title on the public page is not confirmed: a script builds the library's record pages in the browser, so a person has to open it. The tool covers graduate theses and dissertations, not the faculty papers and archives in the Digital Repository.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, with the condition "require official permitted API/current collection and exact source evidence" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **23 December, 20:01:47 UTC: the address has moved.** Our first search at `utd-ir.tdl.org` answered HTTP 301 to `https://search.library.utdallas.edu/nde/collectionDiscovery`, a page of the library catalog.

## Root cause

The repository has moved. Treasures @ UT Dallas ran on DSpace at `utd-ir.tdl.org`. That address now leads to the library's new "Digital Repository", a set of collections in its catalog (Ex Libris Alma). The library announced the new platform in March 2026. We found no notice that Treasures would close, and the live directory still lists the old address.

Confidence: high. Confirmed on 23 December 2026: the old address redirects, and the catalog finds the theses.

## Correction

The tool for the old address is gone. The new one searches the collection "UT Dallas Theses and Dissertations" through the library catalog's open search (SRU). The collection's number, 61266513520001421, stands in the catalog entries themselves. The live directory needs the new address too.

Built: `utdallas_theses_direct_search` and `utdallas_theses_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** A person opens the public page once and compares the title. The project owner decides whether that completes the check. Ask UT Dallas Libraries, libspco@utdallas.edu, whether they welcome the tool, before a release.

## Live check

- **23 December 2026, 20:01:47 UTC, no pass with an earlier tool for Treasures @ UT Dallas.** 1 request, last answer HTTP 301. Not shown: known record found by search, same record by lookup, second page, title on the public page.
- **23 December 2026, 21:01:21 UTC, one look.** Ask whether the library's documented SRU search is open, and where three known theses are now. HTTP 200.
- **23 December 2026, 21:03:01 UTC, one look.** Test the search that the tool would send: keywords inside the library's collection of UT Dallas theses. HTTP 200.
- **23 December 2026, 21:11:54 UTC, no pass.** 3 requests, last answer HTTP 200. Not shown: title on the public page.

Every request and answer: [receipts/089.json](../receipts/089.json).

To finish it, a person opens [the public page](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9927940413901421) and compares its title with "Advancements in domain adaptation for speaker recognition and effective speaker de-identification".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Advancements in domain adaptation for speaker recognition and effective speaker de-identification](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9927940413901421), with the search "speaker recognition"
- [Artificial Software Diversification Through Program Synthesis](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9928415266701421), with the search "software diversification program synthesis"

## Repository and search

| | |
| --- | --- |
| Official repository | [Digital Repository, formerly Treasures @ UT Dallas](https://search.library.utdallas.edu/nde/collectionDiscovery) ([official](https://library.utdallas.edu/special-collections-archives/digital-collections/)) |
| Software | The old address ran on DSpace, hosted by the Texas Digital Library (TDL). In March 2026 the library chose Ex Libris Alma Specto for its digital collections ([supplier](https://clarivate.com/news/clarivate-selected-by-university-of-texas-at-dallas-libraries-to-provide-alma-specto/)). |
| Search | `GET https://utdallas.alma.exlibrisgroup.com/view/sru/01UT_DALLAS?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=5&query=alma.iepa_pid%3D%3D61266513520001421%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.all_for_ui%20all%20%22speaker%20recognition%22` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Exact record | `GET https://utdallas.alma.exlibrisgroup.com/view/sru/01UT_DALLAS?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=2&query=alma.iepa_pid%3D%3D61266513520001421%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.mms_id%3D%3D9927940413901421` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma{id}` ([official](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS%3ANDE&docid=alma9928188021701421&lang=en)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** The catalog covers everything that the library owns. Every request names the library's own collection of this university's theses. A lookup succeeds only if that collection holds the record, the library shows it to the public, and it has the number that was asked for.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- The library can close the file of a thesis to people outside the university, and show only its entry. The tool shows only the entry and its link. ([official](https://tdl-ir.tdl.org/items/3cd32751-25e7-4beb-bf26-2d052c279aa1))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- The catalog website can show guests a CAPTCHA. Do not try to pass or avoid it. ([official](https://knowledge.exlibrisgroup.com/Primo/Release_Notes/002Primo_VE/2026/010Primo_VE_2026_Release_Notes?mon=All))
- Questions about the collections go to libspco@utdallas.edu, and about the catalog to circ@utdallas.edu. ([official](https://library.utdallas.edu/special-collections-archives/digital-collections/))

## Still open

- Does the library welcome a small public search tool here? The supplier describes this search as a service for other library systems. We have not asked.
- Is every thesis from Treasures in this collection? Slides by library staff from May 2025 say that Treasures held those of 2011 to 2020 ([slides](https://tdl-ir.tdl.org/items/3cd32751-25e7-4beb-bf26-2d052c279aa1)).
- Where are the faculty papers from Treasures? We do not know the number of their collection.
- Do old record links lead anywhere? Some catalog entries still carry a link to `utd-ir.tdl.org`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
