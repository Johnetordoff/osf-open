# 132 · University of Maine

**Not built yet: needs one live look.** Specto, the university's repository since June 2026, publishes no open search for programs. The university's research data archive runs software with a documented one, but that software's standard robots.txt closes the site to programs.

## What failed

- **No request to this repository is on record.** A draft on another branch stopped because no address for the search was known ([draft](https://github.com/Johnetordoff/osf-open/blob/fb04291e8fe11d61d67793a735971594f5fcf660/institutional-finders/unqualified.json)).

## Root cause

The old repository, DigitalCommons@UMaine, closed in June 2026. Its successor, Specto, appears only inside the library catalogue, and no open search or feed address is published.

Confidence: high. To confirm: The library says whether Specto has an open feed.

## Correction

Read the archive's robots.txt first, and stop if it closes the search address. If it is open, search the archive and label it as research data, never as Specto. Ask the library whether Specto has an open feed.

**Next step:** Read the archive's robots.txt. The project owner decides whether the data archive can stand for the university.

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records:

- [NESS-monthly](https://dataverse.acg.maine.edu/dvn/faces/study/StudyPage.xhtml?globalId=hdl:TEST/10301) (`hdl:TEST/10301`)
- [Replication data for: Evaluating the impact of abrupt changes in forest policy and management practices on landscape dynamics: analysis of a Landsat image time series in the Atlantic Northern Forest](https://dataverse.acg.maine.edu/dvn/faces/study/StudyPage.xhtml?globalId=hdl:TEST/10115) (`hdl:TEST/10115`)

## Repository and search

| | |
| --- | --- |
| Official repository | [Specto, the University of Maine's institutional repository](https://maine.primo.exlibrisgroup.com/nde/collectionDiscovery?vid=01MAINE_INST:DigCol&collectionId=81521275480008681&lang=en) ([official](https://library.umaine.edu/new-institutional-repository/)) |
| Searched instead | [Maine Dataverse Network](https://dataverse.acg.maine.edu/dvn/) |
| Software | Data archive: Dataverse Network 3.6. Specto: Ex Libris Alma, shown in the Primo VE catalogue. ([official](http://dataverse.acg.maine.edu/dvn/dv/eep)) |
| Search | `GET https://dataverse.acg.maine.edu/dvn/api/metadataSearch/title:{query}` ([usual for this software, not confirmed here](https://github.com/IQSS/dvn/blob/6a9cb81cd9e00d61033a48b2ead4c140b3559906/doc/sphinx/source/dataverse-api-main.rst)) |
| Pages and total | none on the server: every hit comes in one answer, so the tool cuts the pages itself. Total: count the <study> elements inside <searchHits>. |
| Exact record | `https://dataverse.acg.maine.edu/dvn/api/metadata/{id}?formatType=oai_dc` ([usual for this software, not confirmed here](https://github.com/IQSS/dvn/blob/6a9cb81cd9e00d61033a48b2ead4c140b3559906/doc/sphinx/source/dataverse-api-main.rst)) |
| Public page | `https://dataverse.acg.maine.edu/dvn/faces/study/StudyPage.xhtml?globalId={id}` ([official](https://dataverse.acg.maine.edu/dvn/faces/study/StudyPage.xhtml?globalId=hdl%3ATEST%2F10301)) |
| Sign-in | none |

- This searches the data archive, not Specto. The makers' guide for this version documents it: no key for public studies, HTTPS only. We have not seen it answer on this host. Hits are ids only, for example <study ID="hdl:TEST/10301"/>, so read each title with the lookup. Join words with AND, as in title:(Landsat AND forest). Encode the query; it cannot hold a slash. No match gives an empty list, not an error. For Specto itself we found no SRU, OAI-PMH, tab or scope value.
- Same guide. formatType is ddi (the default) or oai_dc, and a missing study gives 404. The title is dc:title, or titl in the DDI form. TEST is also the sample prefix in the makers' guide, so these ids look like local ones, not registered permanent links. The software also has an OAI-PMH service at /dvn/OAIHandler.

**Keeping to this university.** The host dataverse.acg.maine.edu is run by the University of Maine, so the host is the scope. Accept only ids that start with hdl:TEST/, because this software can also list studies copied from other archives. Label the source "University of Maine research data archive", never Specto. Do not use 01MAINE_INST as a filter: every campus of the system shares it. In Specto only the DigCol view with collection 81521275480008681 points to UMaine.

**Other sources.** Maine Policy Review is published by the university, but its host checks for robots, so we leave it alone.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- The robots file shipped with this software closes the whole site ("User-agent: * Disallow: /") and lists /dvn/api/ and /dvn/OAIHandler in commented-out lines. Maine's live file is unknown, though its pages do appear in web search. Read robots.txt first, and stop if it closes /dvn/api/. ([usual for this software, not confirmed here](https://github.com/IQSS/dvn/blob/6a9cb81cd9e00d61033a48b2ead4c140b3559906/tools/installer/dvninstall/robots.txt))
- Data access is listed as open, with some data closed or restricted (re3data, edited July 2025). ([outside source](https://www.re3data.org/repository/r3d100012778))
- Specto: Ex Libris calls the website's /primaws/rest/pub address an internal path, and limits how far guests can page, to "protect the system from automated attacks that manipulate the search-result navigation". The documented Primo Search API needs the library's key. ([official](https://knowledge.exlibrisgroup.com/Primo/Product_Documentation/020Primo_VE/Primo_VE_%28English%29/030Primo_VE_User_Interface/Search_Limitations))

## Still open

- Does the data archive still answer, and does its robots.txt allow the search address?
- May the archive, with about 113 studies, stand for the university?
- Does Specto have an open feed?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
