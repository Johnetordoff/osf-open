# How the 29 compare with the tracker

Checked on 23 December 2026.

## The numbers

| Count | When | Source |
| --- | --- | --- |
| 158 verified, 29 open | 21 December, 14:45 UTC | [Tracker checkpoint](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7916084052) |
| 159 verified, 28 open | 21 December, 18:03 UTC | [Rutgers release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a) |
| 130 hosted, 29 in the registry, 28 pending | 23 December | Live R1 directory |

The recovery list of 29 is the 28 pending universities plus Rutgers. No university is missing from it, and none is on it twice.

## Differences we found

1. **Rutgers is counted as done, but its repository is not covered.** The release covers one record: the citation for a bryophyte collection at the Chrysler Herbarium, hosted on another site. Rutgers stays on this list until its own repository passes.
2. **Thirteen of the 28 have a Finder that reads an index, not the repository.** [#127](https://github.com/Johnetordoff/osf-open/pull/127) added them for 013, 022, 024, 042, 051, 055, 057, 080, 081 and 132 (OpenAlex) and for 039, 067 and 171 (DataCite). They work, and we left them as they are. We do not count them as passes.
3. **The affiliation Finders are not repository evidence either.** The 187 in [`r1/`](../r1/README.md) find papers by an author's university, wherever they were published. The sample records in the live directory come from them. For Johns Hopkins (039) the sample is on Zenodo, not in the listed repository.
4. **Most holds have no recorded refusal.** The [hold of 21 December](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528) covers nine universities on this list: 005, 024, 051, 055, 080, 081, 091, 123 and 167. Only Baylor (005) has a recorded refusal. We kept all nine holds, and the [hold on Weill Cornell](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947) (183). Only the project owner can lift them.
5. **Three universities have a recorded refusal.** Baylor and Boston College's `ur.bc.edu` answered HTTP 403. Lehigh answered 429, at an address that it no longer uses.
6. **Boston College has a second hold, and we sent one request before we connected it to our work.** Harvard Dataverse, which holds some Boston College data, answered 202 on its record page on 20 December, and the project put it on hold. On 23 December we sent one search there. It got a redirect to an outage page. We have sent nothing since, and this tool now uses the Law School's own repository instead.
7. **Three of our sources differ from the live directory.** The directory lists `ur.bc.edu` for Boston College, RAD for UMass Lowell (138) and the new library catalogue view, Specto, for Maine (132). None of them has a search that programs may use. We use the Law School's repository and the older Scholarship@UMass Lowell, and Maine's research data archive would be next. The project owner decides whether a pass there counts.
8. **Another branch covers some of the same repositories.** `claude/optimistic-hamilton-aymvg2` has unreleased Node versions for East Carolina, Boston College, Maine and Tulane, without live checks. Its East Carolina tool has the same name as ours, `ecu_scholarship_direct`. Keep only one. We suggest the Python one, because the project is moving to Python.


## Who can unblock what

| Who | What we need | Universities |
| --- | --- | --- |
| Project owner | Lift the hold, so that one search and one lookup can be sent | 005, 024, 051, 055, 080, 081, 091, 123, 167, 183 |
| Project owner | Accept the source: a part of the university, an older repository, or data by authors | 007, 101, 132, 138 |
| Texas Digital Library, support@tdl.org | Say whether a small read-only client may use the search | 005, then 081, 091, 123 and 167 |
| Lehigh Libraries | Permission and the current harvesting address | 042 |
| Northeastern University Library, Library-Repository-Team@northeastern.edu | Permission | 057 |
| Cornell University Library, [feedback form](https://ecommons.cornell.edu/info/feedback) | Permission | 183 |
| Tulane University Libraries | Whether an open search or feed exists, and its address | 095 |
| University of Maine library | Whether Specto has an open feed | 132 |
| Princeton Research Data Service, prds@princeton.edu | Permission before release, because its record pages have a human check | 067 |
| Carnegie Mellon University Libraries, kilthub@andrew.cmu.edu | Permission before release, because Figshare's terms restrict use in other search tools | 013 |

We have asked nobody yet.

## All 29

| Key | University | Repository | State |
| --- | --- | --- | --- |
| 005 | [Baylor University](incidents/005-baylor.md) | BEARdocs | On hold: refused |
| 007 | [Boston College](incidents/007-boston-college.md) | LIRA, Boston College Law School | Built, not checked live |
| 013 | [Carnegie Mellon University](incidents/013-carnegie-mellon.md) | KiltHub | Built, not checked live |
| 022 | [Drexel University](incidents/022-drexel.md) | Drexel Research Discovery | Not built yet: needs one live look |
| 024 | [East Carolina University](incidents/024-east-carolina.md) | The ScholarShip | On hold |
| 039 | [Johns Hopkins University](incidents/039-johns-hopkins.md) | Johns Hopkins Research Data Repository | Built, not checked live |
| 042 | [Lehigh University](incidents/042-lehigh.md) | The Lehigh Preserve | Blocked: needs permission |
| 051 | [Montana State University](incidents/051-montana-state.md) | ScholarWorks | On hold |
| 055 | [NC State University](incidents/055-nc-state.md) | NC State Repository | On hold |
| 057 | [Northeastern University](incidents/057-northeastern.md) | Digital Repository Service | Blocked: needs permission |
| 067 | [Princeton University](incidents/067-princeton.md) | Princeton Data Commons | Built, not checked live |
| 071 | [Rutgers University-New Brunswick](incidents/071-rutgers.md) | RUcore | Not built yet: needs one live look |
| 080 | [Texas A&M University](incidents/080-texas-am.md) | OAKTrust | On hold |
| 081 | [Texas Tech University](incidents/081-texas-tech.md) | ThinkTech | On hold |
| 089 | [UT Dallas](incidents/089-ut-dallas.md) | Treasures @ UT Dallas | Built, not checked live |
| 091 | [UT San Antonio](incidents/091-ut-san-antonio.md) | Runner Research Press | On hold |
| 093 | [UT Health San Antonio](incidents/093-ut-health-san-antonio.md) | UT Health San Antonio Dataverse, Texas Data Repository | Built, not checked live |
| 095 | [Tulane University](incidents/095-tulane.md) | Tulane University Digital Collections | Blocked: needs the library's answer |
| 101 | [UC Berkeley](incidents/101-uc-berkeley.md) | Dryad data with a UC Berkeley author | Built, not checked live |
| 108 | [UC San Francisco](incidents/108-uc-san-francisco.md) | eScholarship, UC San Francisco | Built, not checked live |
| 109 | [UC Santa Barbara](incidents/109-uc-santa-barbara.md) | eScholarship, UC Santa Barbara | Built, not checked live |
| 110 | [UC Santa Cruz](incidents/110-uc-santa-cruz.md) | eScholarship, UC Santa Cruz | Built, not checked live |
| 123 | [University of Houston](incidents/123-houston.md) | University of Houston Institutional Repository | On hold |
| 132 | [University of Maine](incidents/132-maine.md) | Maine Dataverse Network | Not built yet: needs one live look |
| 133 | [University of Maryland, Baltimore County](incidents/133-umbc.md) | ScholarWorks@UMBC | Built, not checked live |
| 138 | [UMass Lowell](incidents/138-umass-lowell.md) | Scholarship@UMass Lowell | Built, not checked live |
| 167 | [UT Southwestern](incidents/167-ut-southwestern.md) | UT Southwestern Institutional Repository | On hold |
| 171 | [University of Virginia](incidents/171-virginia.md) | LibraData, University of Virginia Dataverse | Built, not checked live |
| 183 | [Weill Cornell Medicine](incidents/183-weill-cornell.md) | Weill Cornell Medicine in eCommons | On hold: human check |

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
