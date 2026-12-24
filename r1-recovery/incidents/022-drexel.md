# 022 · Drexel University

**Search and lookup worked in an earlier version.** On 24 December 2026, an earlier version of the tool searched the collection of Drexel theses in the library catalog, found a known record, read the same record by its ID and moved on by one page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same. The present version has not run live yet. The title on the public page is not confirmed: this kind of library catalog builds its record pages in the browser, so a program is not expected to find a title there. We have not opened one, so a person has to. The tool covers theses and dissertations, not the articles and data in Drexel Research Discovery.

## What failed

- **20 December 2026, 06:35:06 UTC: nothing in an index.** OpenAIRE, an outside index of repositories, returned no records for this one ([run 50591840344](https://github.com/Johnetordoff/osf-open/actions/runs/50591840344)). That says nothing about the repository itself.
- **20 December 2026, 06:37:28 UTC: no search found.** `GET https://researchdiscovery.drexel.edu/view/google/siteindex.xml` answered HTTP 200 with a site map ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). A site map lists links. It cannot be searched. The log does not print the address. [The script](https://github.com/Johnetordoff/osf-open/blob/59a4844489bc993d5b90f199d60f4c5c838ae639/institutional-finders/r1_openaire_probe.py) builds it. It ran on a GitHub cloud machine and named itself `IndependentResearchFinderQA/0.1`.
- **23 December, 19:59 to 20:01 UTC: no search of the repository's own entries.** We sent five requests to the library's server, and all answered HTTP 200. The harvesting feed returned a known thesis by its ID. The open search (SRU) holds the repository's entry for that thesis too, but without a title or other words, so a search by words does not find that entry. For "MXenes batteries" it gave 38 results. We read five, and they were library books.

## Root cause

The check of 20 December read only the website's site map, which cannot be searched. The library's server offers programs a feed that lists the repository's records, but we found no keyword search of the repository itself. The library catalog runs on the same system, and it has one (SRU). There the library keeps Drexel's theses as a collection of its own, with full entries.

Confidence: high. Confirmed on 23 December 2026: the live check found a known thesis in that collection.

## Correction

The tool searches the collection "Drexel Electronic Theses, Dissertations, and Graduate Projects" through the library catalog's open search (SRU). The collection's number, 61152559660004721, stands in the catalog entries themselves. The one thesis that we followed has two entries: one in the catalog, which the search finds, and one in the repository, which it does not. We do not know whether every thesis has both. The tool links to the catalog page.

Built: `drexel_theses_direct_search` and `drexel_theses_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Run the live check once more, because the tool has changed since. A person then opens the public page once and compares the title. The project owner decides whether that completes the check. The owner also says whether theses alone count. Ask Drexel Libraries, libsystems@drexel.edu, whether they welcome the tool, before a release.

## Live check

- **23 December 2026, 19:59:55 UTC, one request.** We read one known record in the repository's feed, to learn the name of its set. The set is `drexelpublished`. HTTP 200.
- **23 December 2026, 20:00:50 UTC, one request.** We asked whether the library's server offers the search for library systems (SRU). It does. HTTP 200.
- **23 December 2026, 20:01:10 UTC, one request.** We searched it for "MXenes batteries". It gave 38 results, and the five shown were library books. HTTP 200.
- **23 December 2026, 20:01:17 UTC, one request.** We asked it for a known thesis by its ID. It gave one entry, without a title. HTTP 200.
- **23 December 2026, 20:01:33 UTC, one request.** We asked for the same entry again, this time only if it holds the words "MXenes batteries". No result, so a search by words does not find that entry. HTTP 200.
- **23 December 2026, 20:59:58 UTC, one request.** We read the server's robots.txt. It leaves the feed and the search open and asks for 10 seconds between requests. HTTP 200.
- **23 December 2026, 21:00:53 UTC, one request.** We searched for title words of another known thesis, from 2015. It was the only result. HTTP 200.
- **23 December 2026, 21:01:59 UTC, one request.** We read the catalog entry of that thesis. It names the library's collection of theses, but holds no link to the repository. HTTP 200.
- **23 December 2026, 21:02:58 UTC, one request.** We tried the search that the tool sends, inside that collection. The thesis was found. HTTP 200.
- **23 December 2026, 22:01:31 UTC, one request.** We looked for a second known thesis with the same search. It gave 15 theses, both known ones among them. HTTP 200.
- **23 December 2026, 22:16:52 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the way the tool reads the catalog's answers has changed. The requests are the same.
- **24 December 2026, 00:06:49 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the code that all tools share has changed: the project's part of it and three details in ours.
- **24 December 2026, 01:50:12 UTC, no pass with an earlier version.** 3 requests, last answer HTTP 200. Not shown: title on the public page. Since then the check of page 2 has become stricter, and three details of the code that all tools share have changed. The requests of the tool are the same.

Every request, with its time, address and HTTP status: [receipts/022.json](../receipts/022.json). The text of the answers is not kept there.

To finish it, a person opens [the public page](https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma991007976159704721) and compares its title with "Capacitive Performance of Two-Dimensional Metal Carbides".

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Capacitive Performance of Two-Dimensional Metal Carbides](https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma991007976159704721), with the search "two-dimensional metal carbides"
- [Chemistry of two-dimensional transition metal carbides (MXenes)](https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma991001688209704721), with the search "transition metal carbides MXenes chemistry"

## Repository and search

| | |
| --- | --- |
| Official repository | [Drexel Research Discovery](https://researchdiscovery.drexel.edu/) ([official](https://libguides.library.drexel.edu/researchDiscovery)) |
| Software | Repository: Ex Libris Esploro. Catalog, which the tool searches: Ex Libris Alma. ([official](https://library.drexel.edu/improvingdiscoverability)) |
| Search | `GET https://drexel.alma.exlibrisgroup.com/view/sru/01DRXU_INST?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=5&query=alma.iepa_pid%3D%3D61152559660004721%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.all_for_ui%20all%20%22two%20dimensional%20metal%20carbides%22` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Exact record | `GET https://drexel.alma.exlibrisgroup.com/view/sru/01DRXU_INST?version=1.2&operation=searchRetrieve&recordSchema=mods&startRecord=1&maximumRecords=2&query=alma.iepa_pid%3D%3D61152559660004721%20and%20alma.mms_tagSuppressed%3Dfalse%20and%20alma.mms_id%3D%3D991007976159704721` ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/)) |
| Public page | `https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma{id}` (put together by us, and not opened yet) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** The catalog covers everything that the library owns. Every request names the library's own collection of this university's theses. A lookup succeeds only if that collection holds the record, the library shows it to the public, and it has the number that was asked for.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index](../../plugins/r1-repositories/finder-for-drexel-research-discovery/README.md). It is not counted as a pass. OpenAlex still lists its source, `S7407064447`, under the name of an older Drexel repository, [iDEA](https://openalex.org/S7407064447), but most of the entries that we looked at come from the feed of Drexel Research Discovery and link there. The tracker also named a plant collection of the Academy of Natural Sciences of Drexel University as a candidate. It says that the tie to Drexel does not by itself make the collection the campus's own, and that the repository itself stays the first choice ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7912669581)). We sent nothing there.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- Ex Libris, which runs the catalog, offers this search to other library systems. It does not support bulk export, and one search gives at most 10,000 records. Each library switches the search on and can ask for a login. ([official](https://developers.exlibrisgroup.com/alma/integrations/sru/))
- robots.txt on this server closes `/primaws`, `/discovery/search` and `/nde/search` to all programs. The tool does not use them. It asks for 10 seconds between requests, and the tool keeps to that. It also closes the whole server to ten named crawlers, such as GPTBot. We read it on 23 December 2026. ([official](https://drexel.alma.exlibrisgroup.com/robots.txt))
- The repository also has a harvesting feed (OAI-PMH). It lists records and cannot search, so the tool does not use it. ([official](https://developers.exlibrisgroup.com/esploro/integrations/oai/))
- A public log of 30 November 2026 records that robots.txt of the repository's website closed its file addresses, `/view/delivery/`, to a script. Do not fetch files. ([outside source](https://github.com/johanna-einsiedler/genai-at-work/blob/95f0b064020e4acea0e1e2822a2cd4423f743c6f/screening/abstract/T3/pdfs/fetch_log.csv))
- Ex Libris calls the catalog website's own data address, `/primaws/rest/pub`, an internal path. The tool does not use it. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/Go_VE/Step_3:_Configuration/080Go_VE:_Converting_Primo_APIs_for_Use_in_Primo_VE))

## Still open

- Does the library welcome a small public search tool here? The supplier describes this search as a service for other library systems. We have not asked.
- Does the library still add new theses to this collection? The newest of the ten that we read is from 2023.
- May the theses stand for the repository? It also lists articles and data, which this tool does not find.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
