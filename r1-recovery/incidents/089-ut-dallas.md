# 089 · UT Dallas

**Search and lookup work, and a person confirmed the title.** On 24 December 2026, one run searched the collection "UT Dallas Theses and Dissertations", found a known record, read the same record by its ID and moved on by one page. A program could not confirm the title on the public page: this kind of library catalog builds its record pages in the browser, so a program is not expected to find a title there. Our program did not open one. John Tordoff opened it on 24 December 2026 and the title matched. The tool covers graduate theses and dissertations, not the faculty papers and archives in the Digital Repository.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, with the condition "require official permitted API/current collection and exact source evidence" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).
- **30 November 2026: an outside project met a redirect.** An old item page led to a general page of the library catalog ([outside source](https://github.com/damnbitimcrit/evo-comp-arch/blob/50c2a6193135b0975d8cd5d53b1e514b2781c50b/evidence/prior-art/inaccessible.md)). So the site had moved before our first request.
- **23 December, 20:01:47 UTC: the address has moved.** Our first search at `utd-ir.tdl.org` answered HTTP 301 to `https://search.library.utdallas.edu/nde/collectionDiscovery`, a page of the library catalog.

## Root cause

The repository has moved. Treasures @ UT Dallas ran on DSpace at `utd-ir.tdl.org`. That address now leads to the library's "Digital Repository", a set of collections in its catalog (Ex Libris Alma). We found no notice that Treasures would close, and the live directory still lists the old address. In March 2026 the library announced a newer product for its digital collections, Alma Specto ([library news](https://library.utdallas.edu/2026/03/23/ut-dallas-libraries-adopt-alma-specto-as-next-generation-digital-platform/)). We do not know whether that caused the move.

Confidence: high. Confirmed on 23 December 2026: the old address redirects, and the catalog finds the theses.

## Correction

The tool for the old address is gone. The new one searches the collection "UT Dallas Theses and Dissertations" through the library catalog's open search (SRU). The collection's number, 61266513520001421, stands in the catalog entries themselves. The live directory needs the new address too.

Built: `utdallas_theses_direct_search` and `utdallas_theses_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** The title is confirmed. The project owner decides whether that completes the check. The owner also says whether theses alone count. Ask UT Dallas Libraries, libspco@utdallas.edu, whether they welcome the tool, before a release.

## Live check

- **23 December 2026, 20:01:47 UTC, no pass with an earlier tool for Treasures @ UT Dallas.** 1 request, last answer HTTP 301. Not shown: known record found by search, same record by lookup, second page, title on the public page.
- **23 December 2026, 21:01:21 UTC, one request.** We asked whether the catalog's search for library systems (SRU) is open, and where three known theses are now. It is open. Two of them are in the collection that the tool searches. The third, an honors thesis of 2025, is in the catalog but not in that collection. HTTP 200.
- **23 December 2026, 21:03:01 UTC, one request.** We tried the search that the tool sends. It gave 133 theses. HTTP 200.
- **23 December 2026, 21:11:54 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the tool has changed: it waits 10 seconds between requests, and it reads the catalog's answers in a new way. The requests are the same.
- **23 December 2026, 22:02:59 UTC, one request.** We read the server's robots.txt. It leaves the search open and asks for 10 seconds between requests. HTTP 200.
- **23 December 2026, 23:11:35 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then one detail has changed: a stray control character in a record no longer hides the whole answer. The requests are the same.
- **24 December 2026, 00:11:36 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 01:50:38 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.
- **24 December 2026, 03:51:16 UTC, no pass.** 3 requests, last answer HTTP 200. Not shown: title on the public page.
- **24 December 2026, title checked by a person.** John Tordoff, the project owner, opened the public page and reported that it shows the same title: "Advancements in domain adaptation for speaker recognition and effective speaker de-identification".

Every request, with its time, address and HTTP status: [receipts/089.json](../receipts/089.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9927940413901421) and compares its title with "Advancements in domain adaptation for speaker recognition and effective speaker de-identification".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Advancements in domain adaptation for speaker recognition and effective speaker de-identification](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9927940413901421), with the search "speaker recognition"
- [Artificial Software Diversification Through Program Synthesis](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma9928415266701421), with the search "software diversification program synthesis"

## Repository and search

| | |
| --- | --- |
| Official repository | [Digital Repository, where the address of Treasures @ UT Dallas now leads](https://search.library.utdallas.edu/nde/collectionDiscovery) ([official](https://library.utdallas.edu/special-collections-archives/digital-collections/)) |
| Software | Ex Libris Alma, the catalog that the tool searches. The old address ran on DSpace, hosted by the Texas Digital Library (TDL). ([official](https://library.utdallas.edu/2026/03/23/ut-dallas-libraries-adopt-alma-specto-as-next-generation-digital-platform/)) |
| Search | `GET https://utdallas.alma.exlibrisgroup.com/view/sru/01UT_DALLAS?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=5&query=alma.iepa_pid%3D%3D61266513520001421%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.all_for_ui%20all%20%22speaker%20recognition%22` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Exact record | `GET https://utdallas.alma.exlibrisgroup.com/view/sru/01UT_DALLAS?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=2&query=alma.iepa_pid%3D%3D61266513520001421%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.mms_id%3D%3D9927940413901421` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS:NDE&lang=en&docid=alma{id}` ([official](https://search.library.utdallas.edu/nde/fulldisplay?context=L&vid=01UT_DALLAS%3ANDE&docid=alma9928188021701421&lang=en)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** The catalog covers everything that the library owns. Every request names the library's own collection of this university's theses. A lookup succeeds only if that collection holds the record, the library shows it to the public, and it has the number that was asked for. An honors thesis of 2025 that we looked for is in the catalog but not in this collection.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- This server's robots.txt closes `/primaws`, `/discovery/search` and `/nde/search` to all programs and asks for 10 seconds between requests. The tool uses `/view/sru`, which stays open, and now keeps that pause. We read the file on 23 December 2026 at 22:02 UTC, after the first live check, whose requests were 3 seconds apart. It also closes the whole server to ten named crawlers, such as GPTBot. ([official](https://utdallas.alma.exlibrisgroup.com/robots.txt))
- The library can close the file of a thesis to people outside the university, and show only its entry. The tool shows only the entry and its link. ([official](https://tdl-ir.tdl.org/items/3cd32751-25e7-4beb-bf26-2d052c279aa1))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))
- The catalog website can show guests a CAPTCHA. Do not try to pass or avoid it. ([official](https://knowledge.exlibrisgroup.com/Primo/Release_Notes/002Primo_VE/2026/010Primo_VE_2026_Release_Notes?mon=All))
- Questions about the collections go to libspco@utdallas.edu, and about the catalog to circ@utdallas.edu. ([official](https://library.utdallas.edu/special-collections-archives/digital-collections/))

## Still open

- Does the library welcome a small public search tool here? The supplier describes this search as a service for other library systems. We have not asked.
- Is every thesis from Treasures in this collection? The library's page speaks of theses and dissertations "since December 2020" ([official](https://library.utdallas.edu/special-collections-archives/digital-collections/)), and the five entries from this collection that we read are all from 2020 or later. Treasures held theses from 2011 on ([slides](https://tdl-ir.tdl.org/items/3cd32751-25e7-4beb-bf26-2d052c279aa1)), so older ones may be missing here.
- Where are the faculty papers from Treasures? We do not know the number of their collection.
- Do old record links lead anywhere? The one of 30 November did not, and some catalog entries still carry a link to `utd-ir.tdl.org`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
