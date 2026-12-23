# How the 29 compare with the tracker

Checked on 23 December 2026. The list of 29 matches the pending queue, plus Rutgers, which the project had already counted.

## The numbers

| Count | When (UTC) | Source |
| --- | --- | --- |
| 158 counted, 29 open | 21 December, 14:45 | [Tracker checkpoint](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7916084052) |
| 159 counted, 28 open (our sum) | 21 December, 18:03 | [Rutgers release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a) |
| 130 hosted, 29 in the registry, 28 pending | 23 December, 18:11 | [Live R1 directory](https://r1-research-finder.johnetordoff.chatgpt.site/), tool `r1_campuses` |

130 and 29 make the 159. The recovery list is the 28 pending universities and Rutgers. No pending university is missing from it, and none is on it twice.

## Differences we found

### What "counted" means

1. **Rutgers (071) is counted, but its repository is not covered.** The release covers one record: the citation for a bryophyte collection at the Chrysler Herbarium, hosted on another site. Rutgers stays on this list until its own repository passes.
2. **Fifteen others are counted through another source than the repository the directory lists.** Eleven use a law school's collection (019, 025, 028, 030, 031, 097, 120, 121, 141, 142, 157). Kent State (041) has a plant collection's citation, Penn State (066) map layers, Tufts (094) its data on Harvard Dataverse, and Harvard (034) Harvard Dataverse instead of DASH. We did not reopen them. If the rule for Rutgers holds, it holds for them too.
3. **34 of the 130 hosted Finders read an index**, DataCite (28) or OpenAIRE (6), and not the repository. The [test settings](https://github.com/Johnetordoff/osf-open/blob/8a56d797187982657b2f2bdf74037bbef5c8db86/analytics/finder_cases/connected.json) show which.
4. **The 158 were not checked again.** The tracker itself calls them [not requalified](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7888462837). The project's [live run of 23 December](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549) could not check 129 of the 130 hosted ones, because they need a sign-in, and the check of the last one, Harvard Dataverse, failed.

### Finders that are not evidence for the 29

5. **Thirteen of the 28 pending ones have a Finder that reads an index.** [#127](https://github.com/Johnetordoff/osf-open/pull/127) added them for 013, 022, 024, 042, 051, 055, 057, 080, 081 and 132 (OpenAlex) and for 039, 067 and 171 (DataCite). We left them as they are and do not count them as passes. Maine's covers a repository that closed in June 2026.
6. **The affiliation Finders** in [`r1/`](../r1/README.md) find papers by an author's university, wherever they were published. The sample records in the live directory come from them. For Johns Hopkins (039) the sample is on Zenodo, not in the listed repository.
7. **Virginia (171) already had a direct Finder.** The existing [Finder for University Repositories](../plugins/finder-for-university-repositories) searches the same site. It shows at most three results and no second page, which the tracker's test asks for. The new one does both. Keep only one in a release.

### Holds and refusals

8. **Most holds have no recorded refusal.** The [hold of 21 December](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528) covers nine universities on this list: 005, 024, 051, 055, 080, 081, 091, 123 and 167. Only Baylor (005) has a recorded refusal. We kept all nine, and the [hold on Weill Cornell](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947) (183). The tracker lets a hold end when a change in permission and an exact proof are documented. The project owner decides that.
9. **Three universities had a recorded refusal before our work.** Baylor and Boston College's `ur.bc.edu` answered HTTP 403. Lehigh answered 429, at an address that it no longer uses.
10. **The same comment says "resolve known source holds first"** for a second group: 007, 039, 067, 093, 101, 138, 171 and 183. For some of them no hold is on record. We read it this way: no request where a hold or a check for robots is known (067, 183, and Boston College's two other sites), and one careful live check for the rest.
11. **Boston College has a second hold, and we sent one request before we connected it to our work.** Harvard Dataverse, which holds some Boston College data, answered 202 on its record page on 20 December, and the project put it on hold. On 23 December at 18:39 UTC we sent one search there. It got a redirect to an outage page. We have sent nothing since, and this tool uses the Law School's own repository instead.

### Addresses and names

12. **UT Dallas (089) has moved.** The directory still lists `utd-ir.tdl.org`. That address now leads to the library's new [Digital Repository](https://search.library.utdallas.edu/nde/collectionDiscovery), so the directory needs the new address.
13. **Six of our tools do not cover the whole repository that the directory lists.** The project owner decides whether a pass there counts.
    - Two use another source. For Boston College (007) the directory lists `ur.bc.edu`, which refused us, and we use the Law School's repository. For UMass Lowell (138) it lists RAD, whose search needs a sign-in, and we use the older Scholarship@UMass Lowell.
    - Four cover theses only: Drexel (022), Rutgers (071), UT Dallas (089) and Tulane (095).
14. **A second queue names five of the 29.** [QUEUE.md](../institutional-finders/QUEUE.md) approves products for Johns Hopkins (039), UC Berkeley (101), Princeton (067), Carnegie Mellon (013) and Cornell eCommons, which holds the records of Weill Cornell (183). Our tools read the same repositories. Release each under the product name in that queue, not as a second product.
15. **UT San Antonio (091) and UT Health San Antonio (093) merged** on [1 September 2025](https://news.uthscsa.edu/utsa-and-ut-health-san-antonio-complete-merger-to-become-the-university-of-texas-at-san-antonio/). Their repositories are still separate, so we kept both entries.
16. **Another branch covers some of the same repositories.** `claude/optimistic-hamilton-aymvg2` has unreleased Node versions for East Carolina, Boston College, Maine and Tulane, without live checks. One of its tool names equals ours, `ecu_scholarship_direct`. Keep one of the two. We suggest the Python one, because the project is moving to Python.

## Who can unblock what

We have asked nobody yet. Each incident file has the full contact and the question.

| Who | What we need | Universities |
| --- | --- | --- |
| Project owner | Lift the hold, so that one search and one lookup can be sent. No refusal is on record for these. | 024, 051, 055, 080, 081, 091, 123, 167 |
| Project owner | Accept or refuse another source than the listed repository: the Law School's repository, an older repository | 007, 138 |
| Project owner | Accept or refuse a part of the repository: theses only, or for UC Berkeley, Dryad data with a Berkeley author | 022, 071, 089, 095, 101 |
| Project owner | Say whether the tools may name the project when they send a request. Now they use the neutral name `research-metadata-check/1.0`. | all |
| Project owner | Say whether a person's look at the public page completes the check, where a program cannot read that page | 013, 067, 089, 095, 108, 109, 110, 133, 171 |
| Texas Digital Library (TDL), support@tdl.org | Say whether a small read-only tool may use the search. Its office is closed until 1 January, and the help desk is back on 4 January 2027. | 005 first, then 081, 091, 093, 123, 167 |
| Texas A&M University Libraries, digital@library.tamu.edu | Say whether a tool that shows a few results at a time fits the user agreement, and whether Galveston records count | 080 |
| Cornell University Library, [feedback form](https://ecommons.cornell.edu/info/feedback) | Permission | 183 |
| Princeton Research Data Service, prds@princeton.edu | Permission before the first request, because a human check is meant to cover the addresses that the tool uses | 067 |
| Figshare support, and Carnegie Mellon University Libraries, kilthub@andrew.cmu.edu | Say whether Figshare's terms allow a free search tool for other people | 013 |
| Lehigh Libraries, preserve@lehigh.edu | Permission and the current harvesting address | 042 |
| Northeastern University Library, Library-Repository-Team@northeastern.edu | Permission, and which public collection to search | 057 |
| University of Maine library, um.library.spc@maine.edu | Open the catalog's search for programs, or give us a login that can only read | 132 |
| UMass Lowell Library | Say whether the older repository still runs | 138 |
| Drexel University Libraries, libsystems@drexel.edu; UT Dallas Libraries, libspco@utdallas.edu; Tulane University Libraries, digital@tulane.edu | Say whether they welcome the tool, before a release. Their search is open, but its supplier describes it as a service for library systems. | 022, 089, 095 |

## Tests

Run on 23 December 2026:

| Test | Code | Result |
| --- | --- | --- |
| Offline tests of these tools, `r1-recovery/test_recovery.py` | commit `c8c918f` and the settings in this folder | 65 of 65 pass |
| All offline checks of the project, the commands of `scripts/check_offline.sh` | commit `1adc0fe`, before the library catalog tools were added | all pass |
| Live checks | the commit named in each receipt | see each incident file and [receipts/](receipts) |

## All 29

| Key | University | Repository | State |
| --- | --- | --- | --- |
| 005 | [Baylor University](incidents/005-baylor.md) | BEARdocs | On hold: refused |
| 007 | [Boston College](incidents/007-boston-college.md) | LIRA, Boston College Law School | Built, not checked live |
| 013 | [Carnegie Mellon University](incidents/013-carnegie-mellon.md) | KiltHub | Built, not checked live |
| 022 | [Drexel University](incidents/022-drexel.md) | Drexel Electronic Theses, Dissertations, and Graduate Projects | Built, not checked live |
| 024 | [East Carolina University](incidents/024-east-carolina.md) | The ScholarShip | On hold |
| 039 | [Johns Hopkins University](incidents/039-johns-hopkins.md) | Johns Hopkins Research Data Repository | Built, not checked live |
| 042 | [Lehigh University](incidents/042-lehigh.md) | The Lehigh Preserve | Blocked: needs permission |
| 051 | [Montana State University](incidents/051-montana-state.md) | ScholarWorks | On hold |
| 055 | [NC State University](incidents/055-nc-state.md) | NC State Repository | On hold |
| 057 | [Northeastern University](incidents/057-northeastern.md) | Digital Repository Service | Blocked: needs permission |
| 067 | [Princeton University](incidents/067-princeton.md) | Princeton Data Commons | On hold: needs permission |
| 071 | [Rutgers University-New Brunswick](incidents/071-rutgers.md) | RUcore theses | Built, not checked live |
| 080 | [Texas A&M University](incidents/080-texas-am.md) | OAKTrust | On hold |
| 081 | [Texas Tech University](incidents/081-texas-tech.md) | ThinkTech | On hold |
| 089 | [UT Dallas](incidents/089-ut-dallas.md) | UT Dallas Theses and Dissertations | Search and lookup work; public page not confirmed |
| 091 | [UT San Antonio](incidents/091-ut-san-antonio.md) | Runner Research Press | On hold |
| 093 | [UT Health San Antonio](incidents/093-ut-health-san-antonio.md) | UT Health San Antonio Dataverse, Texas Data Repository | Built, not checked live |
| 095 | [Tulane University](incidents/095-tulane.md) | Tulane Theses and Dissertations Archive | Search and lookup work; public page not confirmed |
| 101 | [UC Berkeley](incidents/101-uc-berkeley.md) | Dryad data with a UC Berkeley author | Built, not checked live |
| 108 | [UC San Francisco](incidents/108-uc-san-francisco.md) | eScholarship, UC San Francisco | Search and lookup work; public page not confirmed |
| 109 | [UC Santa Barbara](incidents/109-uc-santa-barbara.md) | eScholarship, UC Santa Barbara | Built, not checked live |
| 110 | [UC Santa Cruz](incidents/110-uc-santa-cruz.md) | eScholarship, UC Santa Cruz | Built, not checked live |
| 123 | [University of Houston](incidents/123-houston.md) | University of Houston Institutional Repository | On hold |
| 132 | [University of Maine](incidents/132-maine.md) | Specto, University of Maine Collections | Blocked: the library's search needs a login |
| 133 | [University of Maryland, Baltimore County](incidents/133-umbc.md) | ScholarWorks@UMBC | Search and lookup work; public page not confirmed |
| 138 | [UMass Lowell](incidents/138-umass-lowell.md) | Scholarship@UMass Lowell | Built, but the site did not answer |
| 167 | [UT Southwestern](incidents/167-ut-southwestern.md) | UT Southwestern Institutional Repository | On hold |
| 171 | [University of Virginia](incidents/171-virginia.md) | LibraData, University of Virginia Dataverse | Search and lookup work; public page not confirmed |
| 183 | [Weill Cornell Medicine](incidents/183-weill-cornell.md) | Weill Cornell Medicine in eCommons | On hold: human check |

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
