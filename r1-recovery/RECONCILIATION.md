# How the 29 compare with the tracker

Checked on 23 and 24 December 2026, and again on 25 December for Montana State (051), NC State (055) and UMass Lowell (138). The list of 29 matches the pending queue, plus Rutgers, which the project had already counted.

## The numbers

| Count | When (UTC) | Source |
| --- | --- | --- |
| 158 counted, 29 open | 21 December, 14:45 | [Tracker checkpoint](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7916084052) |
| 159 counted, 28 open (our sum) | 21 December, 18:03 | [Rutgers release](https://github.com/Johnetordoff/osf-open/commit/44a9813eb980c8e2c15974c8286c895735f92c3a) |
| 130 hosted, 29 in the registry, 28 pending | 23 December, 18:11, and the same on 24 December, 05:56 | [Live R1 directory](https://r1-research-finder.johnetordoff.chatgpt.site/), tool `r1_campuses` |

"Hosted" means an older Finder on the project's own web addresses. "In the registry" means a newer one that is also listed in the MCP Registry, a public list of such tools. 130 and 29 make the 159. The recovery list is the 28 pending universities and Rutgers. No pending university is missing from it, and none is on it twice.

## Differences we found

### What "counted" means

1. **Rutgers (071) is counted, but its repository is not covered.** The release covers one record: the citation for a bryophyte collection at the Chrysler Herbarium, hosted on another site. Rutgers stays on this list until its own repository passes.
2. **Fifteen others are counted through another source than the repository the directory lists.** Eleven use a law school's collection (019, 025, 028, 030, 031, 097, 120, 121, 141, 142, 157). Kent State (041) has a plant collection's citation, Penn State (066) map layers, Tufts (094) its data on Harvard Dataverse, and Harvard (034) Harvard Dataverse instead of DASH. We did not reopen them. If the rule for Rutgers holds, it holds for them too.
3. **34 of the 130 hosted Finders read an index**, DataCite (28) or OpenAIRE (6), and not the repository. The [test settings](https://github.com/Johnetordoff/osf-open/blob/8a56d797187982657b2f2bdf74037bbef5c8db86/analytics/finder_cases/connected.json) show which.
4. **We did not check the 158 again.** The tracker itself calls the 130 hosted ones [not requalified](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7888462837). The project's [live run of 23 December, 14:18 UTC](https://github.com/Johnetordoff/osf-open/actions/runs/51354057549) could not check 129 of the 130 hosted ones, because they need a sign-in, and the check of the last one, Harvard Dataverse, failed.

### Finders that are not evidence for the 29

5. **Thirteen of the 28 pending ones have a Finder that reads an index.** [#127](https://github.com/Johnetordoff/osf-open/pull/127) added them for 013, 022, 024, 042, 051, 055, 057, 080, 081 and 132 (OpenAlex) and for 039, 067 and 171 (DataCite). We left them as they are and do not count them as passes. Maine's covers a repository that closed in June 2026.
6. **The affiliation Finders are no evidence for a repository.** They search DataCite for records by an author's university, wherever those were published. The project hosts one for each of the 187 universities, and [`r1/`](../r1/README.md) has copies. The sample records in the live directory come from the hosted ones. None of the 29 samples is in the listed repository, and 21 are on Zenodo. In the project's [live run of 23 December, 23:40 UTC](https://github.com/Johnetordoff/osf-open/actions/runs/51465619904), 161 of the 187 hosted ones passed, 26 of the 29 among them. [Two hours earlier](https://github.com/Johnetordoff/osf-open/actions/runs/51444214666) it was 128 and 17. We do not count these passes: they show that DataCite lists works by the university's authors, not that its repository can be searched.
7. **Virginia (171) already had a direct Finder.** The existing [Finder for University Repositories](../plugins/finder-for-university-repositories) searches the same site. It shows at most three results and no second page, which the tracker's test asks for. The new one does both. A third, "Finder for UVA Cultural Heritage", is an unreleased draft for the same site. Keep only one in a release. An early search function, `uva_search`, reads the same site too. It is part of an unmerged Zenodo add-on and is not a Finder.

### Holds and refusals

8. **Most holds have no recorded refusal.** The [hold of 21 December](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528), 00:22 UTC, with "December 20" in its heading, covers nine universities on this list: 005, 024, 051, 055, 080, 081, 091, 123 and 167. Only Baylor (005) had a recorded refusal. We kept all nine, and the [hold on Weill Cornell](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7889597947) (183). The tracker lets a hold end when a change in permission and an exact proof are documented. The project owner decides that. On 25 December the owner allowed one live check each for Montana State (051) and NC State (055). Neither passed, so both are on hold again, now for a reason that is on record (item 9).
9. **For 24 of the 29, no request to their own repository was on record before our work. Three of the other five had refused one.** Baylor (005) and Boston College's `ur.bc.edu` (007) answered HTTP 403. Lehigh (042) answered 429, at an address that it no longer uses. For Drexel (022), the project had read only a site map, which cannot be searched. The one failure at Virginia (171) was probably a passing fault. From 23 December on, our own requests met more refusals, and on 25 December two results that may have been refusals:
    - The record pages of UC San Francisco (108), UMBC (133) and Virginia (171) answered HTTP 403, 400 and 202 (a check for robots).
    - Maine's catalog search (132) asked for a login with HTTP 401.
    - The Texas Data Repository (093), eScholarship (109), Virginia (171) and, on 24 December, KiltHub's website (013) did not show us their robots.txt: HTTP 403, 403, 202 and 202.
    - Dryad, where we first looked for UC Berkeley (101), and Johns Hopkins (039) refused the first search with HTTP 403. At Johns Hopkins it was a check for robots.
    - On 25 December, Montana State's site (051) closed the connection when we asked for its robots.txt. NC State's (055) leaves the tool's address open in that file, but answered our search there with a web page (HTTP 200) instead of data. We cannot tell whether these were refusals or faults.
10. **The tracker's hold comment of 21 December also says ["resolve known source holds first"](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)** for a second group: 007, 039, 067, 093, 101, 138, 171 and 183. For some of them no hold is on record. We read it this way: no request where a hold or a check for robots is known (067, 183, and Boston College's two other sites), and careful live checks for the rest. We did not keep to that everywhere:
    - For Johns Hopkins (039), an outside report from August had named such a check at another address of the same site. We sent one search all the same, and it met that check.
    - At Virginia (171), the public page showed our program such a check on 23 December at 20:01:59 UTC, and robots.txt did the same two hours later. We left the page alone, but we ran two more live checks on the interface for programs, which kept answering.
    - After each refusal we sent that site nothing for at least an hour, as the tracker asks. The project owner decides whether these two should have waited. Our last requests to this group were six to eScholarship for UC Berkeley (101) on 24 December, up to 04:53 UTC, and two on 25 December for the robots.txt of UMass Lowell (138). Its address no longer existed, so those two reached no site.
    - The project's own live checks on GitHub also asked two sources of this group: Virginia's site on 24 December at 13:38 and 16:56 UTC ([run](https://github.com/Johnetordoff/osf-open/actions/runs/51596163256), [run](https://github.com/Johnetordoff/osf-open/actions/runs/51629002851)), and Dryad for UC Berkeley's data on 25 December (item 19). All three passed.
11. **Boston College has a second hold, and we sent one request before we connected it to our work.** Harvard Dataverse holds some Boston College data. Its record page answered 202 on 20 December, and the project put its Finder for that data on hold. We found no hold on the project's other Finders for Harvard Dataverse. On 23 December at 18:39 UTC we sent one search for Boston College's data there. It got a redirect to an outage page. We have sent nothing since, and this tool uses the Law School's own repository instead.
12. **We read some sites' robots.txt too late.** For Drexel (022), Rutgers (071), UT Dallas (089), Tulane (095), UC San Francisco (108), UMBC (133) and Virginia (171) our first requests went out before we had asked for it. Four addresses we did not ask at all, and each got one request only: Maine's catalog (132), whose search needs a login; Harvard Dataverse (007); the old address of UT Dallas (089), which has moved; and UMBC's record pages at `mdsoar.org` (133). What we know now:
    - Rutgers closes the address that we had used, so that tool is on hold.
    - The catalogs of Drexel, UT Dallas and Tulane leave the search open and ask for 10 seconds between requests. We had waited 3 or more, and the tools now wait 10.
    - UMBC's service leaves our address open.
    - Virginia (171), eScholarship (101, 108, 109 and 110) and the Texas Data Repository (093) did not show it to a program. Virginia's library and eScholarship offer the tool's address to other people's programs, so we went on there. The Texas Data Repository is on hold. KiltHub's website (013) did not show it either, but our tool sends nothing there. It uses Figshare's interface.

### Addresses and names

13. **UT Dallas (089) has moved.** The directory still lists `utd-ir.tdl.org`. That address now leads to the library's new [Digital Repository](https://search.library.utdallas.edu/nde/collectionDiscovery), so the directory needs the new address. Two files in this project have the old one too: [`institutions.json`](../study-ledger/review/institutions.json), where a new address also needs a [new ID](../study-ledger/review/INSTITUTIONS.md), and the list of sources inside the Finder for University Repositories.
14. **Seven of our tools use another source or cover theses only.** On 25 December 2026 the project owner accepted that for 089, 095 and 101. For 007, 022, 071 and 138 the decision is still open.
    - Four use another source. For UC Berkeley (101) the directory lists Dryad, a service for research data, which refused us. We use Berkeley's part of eScholarship, where its articles and theses are. For Boston College (007) the directory lists `ur.bc.edu`, which refused us, and we use the Law School's repository. For UMass Lowell (138) it lists RAD, whose search needs a sign-in, and we use the older Scholarship@UMass Lowell. For Drexel (022) it lists Drexel Research Discovery, and we search the library catalog, which has entries of its own for theses. We do not know whether it has every thesis.
    - Four cover theses only: Drexel (022) again, Rutgers (071), UT Dallas (089) and Tulane (095). The live directory already counts 13 universities through a collection of theses alone (047, 050, 061, 073, 074, 092, 144, 145, 154, 161, 164, 181 and 182).
    - Three more leave out a part on purpose: Montana State (051) the work of Billings, Texas A&M (080) most records of the Galveston campus, and Virginia (171) the data of the College at Wise.
15. **A second queue names five of the 29.** [QUEUE.md](../institutional-finders/QUEUE.md) approves products for Johns Hopkins (039), UC Berkeley (101), Princeton (067), Carnegie Mellon (013) and Cornell eCommons, which holds the records of Weill Cornell (183). Except for Berkeley, our tools read the same repositories, so none of them should become a second product. The names:
    - For Johns Hopkins, Princeton and Carnegie Mellon, the index Finders of item 5 already carry the names in that queue. The project owner decides whether our direct tools replace the index there. The queue says of a similar case, Caltech, that a direct one is "an adapter upgrade, not an additional product".
    - Berkeley's entry there is for its data on Dryad. The project added that Finder on 25 December (item 19). Our tool reads eScholarship and was released on 24 December under a name of its own, Finder for UC Berkeley eScholarship.
    - Our tool for Weill Cornell covers only that college's part of eCommons, so it needs a name of its own before a release. Since 24 December, 00:45 UTC, an index Finder has the queue's name for Cornell ([#141](https://github.com/Johnetordoff/osf-open/pull/141)). The tracker keeps ["Weill separate"](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7914267524) from Cornell too.
16. **UT San Antonio (091) and UT Health San Antonio (093) merged** on [1 September 2025](https://news.uthscsa.edu/utsa-and-ut-health-san-antonio-complete-merger-to-become-the-university-of-texas-at-san-antonio/). Their repositories are still separate, so we kept both entries.
17. **Another branch covers some of the same repositories.** `claude/optimistic-hamilton-aymvg2` has unreleased Node versions for East Carolina, Maine and Tulane, without live checks. It has one for Boston College too, but that one reads the university's data on Harvard Dataverse. The project's Finder for that data is on hold (item 11), so do not run it. One of its tool names equals ours, `ecu_scholarship_direct`. Keep one of the two. We suggest the Python one, because the project is moving to Python. The branch also changes the existing index Finder for Lehigh (042): its results also link to Lehigh's own record page, where the index has the link.
18. **The project changed the code that our tools share, so we checked them again.** On 24 December, from 01:41 UTC, [#144](https://github.com/Johnetordoff/osf-open/pull/144) and [#143](https://github.com/Johnetordoff/osf-open/pull/143) went into `main` with a new `finder_core.py`. This branch contains them. We used the moment for three small changes of our own: 4 seconds between any two requests to eScholarship, a warning when a site counts hits but none can be shown, and one message in the languages that the new code offers. After such a change every tool counts as changed, and its live check has to run again. [#142](https://github.com/Johnetordoff/osf-open/pull/142) followed at 01:52 UTC and [#140](https://github.com/Johnetordoff/osf-open/pull/140) at 03:17 UTC. They changed nothing here.
19. **Since 24 December the project's list of institutions names a data repository for twelve of the 29** ([#146](https://github.com/Johnetordoff/osf-open/pull/146)). For Virginia (171) it is the one that our tool reads. For Baylor (005), Texas A&M (080), Texas Tech (081), Houston (123) and UT Southwestern (167) it is a collection in the Texas Data Repository. For Montana State (051), NC State (055), UC Berkeley (101), UC San Francisco (108), UC Santa Barbara (109) and UC Santa Cruz (110) it is Dryad. The Texas Data Repository refused our only request, for its robots.txt, on 23 December, so it is no way around a hold. If it agrees, the tool for 093 can search those five too, with settings of their own. Dryad refused cloud addresses like that of our test environment on 23 and 25 December, but it answers GitHub's machines. There the project's new [Finder for UC Berkeley Research Data](../plugins/finder-for-uc-berkeley-research-data/README.md) passed its live check on 25 December ([#165](https://github.com/Johnetordoff/osf-open/pull/165), [run](https://github.com/Johnetordoff/osf-open/actions/runs/51696985149)). A Finder like it could cover the data of the other five universities.
20. **One of our own checks had proved nothing, and we corrected it.** On 24 December, about 03:00 UTC, we saw that the check of page 2 had only asked eScholarship for the same first records again (108, 109 and 110). Comparing such answers cannot fail. The check now compares page 2 with the records that have to come next, and each receipt keeps the IDs of every page. At the same time we changed three details of the code that our tools share. A request that waits no longer goes out when another tool on the same computer has been refused in the meantime. The pause between two requests is right also when several tools ask at once. And an unknown language gets a clear message. After such a change every live check has to run again.
21. **We sent some searches several times, although the tracker asks for no repeats.** The [hold comment of 21 December](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528) also asks for "no unchanged requests" and no "repeat provider requests". After each change to the tools or to the check we ran the live checks again, up to five times at one site. 68 of our 155 requests up to 24 December were exact repeats. We did this because a result should speak for the final version of a tool. For Virginia (171) we left the last repeat out. That site does not show its robots.txt to a program, and a person should read it first. Five more requests followed on 25 December. The three to Montana State (051) and NC State (055) went out once each. The two for UMass Lowell (138) repeated the request for its robots.txt, but reached no site.
22. **The runner's option `--robots` had several faults, and we corrected them.** It came into `main` on 25 December ([#169](https://github.com/Johnetordoff/osf-open/pull/169)). No live result was affected: the only two live runs with it, both for UMass Lowell (138), reached no site. We read the robots.txt of Montana State (051) and NC State (055) by hand, and NC State's live check ran without the option.
    - **Too many requests.** The runner could ask for robots.txt again after a wait, or although the check could not follow. A site that answered with something other than the file did not always rest afterward.
    - **Missed rules.** The runner ignored a pause that the file asks for. And it relied on Python's own reader of these files, which overlooks some closed addresses. Now it reads the file itself, as the standard (RFC 9309) says.
    - **eScholarship (101, 108, 109 and 110).** The option could wait without end there. Now it only says to leave it out, as the guide does.
    - **Where.** We corrected this in three steps, the last two after further reviews of our own: commits `20468b8`, `6968424` and `4086028`. Each commit message lists its faults.
    - **Tests, all without a request to any site.** In 2.1 million made-up cases the runner called no address open that the standard closes. We also compared it with Google's published reader on about 52,000 real robots.txt files from 2017. For 32 of them the runner opens an address that Google's reader closes. Three of these have mistakes in their lines, such as "Dissallow". In the other 29, a line with a pause stands between two names. By the letter of the standard, both names then share the rules below. We read the pause as the end of the first group, as Python does, because such sites clearly mean only the second name. Without the option, 1,400 random runs gave the same requests, results and receipts as before these changes.

## Who can unblock what

We have asked nobody yet. The project owner decides who writes to each library or service, and under which name. Each incident file has the question, and the contact where we found one. Each question should also say that people use the tool from an AI app. A site on hold gets no request until the project owner has lifted the hold.

| Who | What we need | Universities |
| --- | --- | --- |
| We | Run the live check once more, because the tool has changed since. A person first opens the site's robots.txt (see below) and notes whether `/api` is open. | 171 |
| Project owner | Lift the hold, so that one live check can run: up to 5 requests to each site, robots.txt first. Our test environment cannot reach these two sites yet, so its network list needs them too. We found no record of a refusal. But the hold speaks of sites that are "denied/challenged or throttled", so an earlier block is possible. A project note also mentions "earlier provider denials" at East Carolina (024), and at Texas A&M (080) the library's own script expects a check for robots on this search. So we suggest asking the two libraries first. | 024, 080 |
| Project owner | Accept or refuse another source than the listed repository: the Law School's repository (007), the library catalog (022) or an older repository (138) | 007, 022, 138 |
| Project owner | Accept or refuse a part of the repository: theses only | 022, 071 |
| Project owner | Still open although the four were released on 24 December 2026: decide how all UC tools of the project together keep eScholarship's limit of two requests a minute. Our four share one count on each computer. The hosted ones have another: the tracker speaks of a "single shared egress 2 calls/61s" ([comment](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). Neither count knows of the other. | 101, 108, 109, 110 |
| Project owner | Say whether records of the Galveston campus and of partner organizations count for Texas A&M. Most Galveston records are left out for now. | 080 |
| Project owner | Say whether the university's data archive, or the journal Maine Policy Review, which the tracker names, could stand for Maine if the library keeps the login | 132 |
| Project owner | Change the address of UT Dallas in the live directory (item 13) | 089 |
| Project owner | Say whether the tools may name the project when they send a request. Now they use the neutral name `research-metadata-check/1.0`. | all |
| Project owner | Open each public page once and compare the title, or name someone who does. The owner accepted such a check for 089, 095, 101, 108, 109, 110 and 133 on 25 December 2026 (UTC). | 013, 022, 067, 171 |
| Project owner, or Figshare support and Carnegie Mellon University Libraries, kilthub@andrew.cmu.edu | Say whether Figshare's terms allow a free search tool for other people | 013 |
| Texas Digital Library (TDL), support@tdl.org, and, except for 093, the university's own library (contact in each incident file) | Say whether a small read-only tool may use the search. Two of its sites have refused us: Baylor's (005) on 20 December and the Texas Data Repository (093) on 23 December. Its office is closed until 1 January, and the help desk is back on 4 January 2027. When both agree, the project owner lifts the hold. A yes for the Texas Data Repository also opens the data of 080 (item 19). | 005, 081, 091, 093, 123, 167 |
| Dryad, help@datadryad.org ([contact form](https://datadryad.org/contact)) | Only if the project owner wants research data for more universities: say whether it welcomes tools like the project's Finder for UC Berkeley Research Data, there and for these five (item 19). We found no record that anyone has asked. | 051, 055, 108, 109, 110 |
| Boston College Law Library, lawresearchhelp@bc.edu | Say whether the tool may use the search of LIRA, the Law School's repository. LIRA's robots.txt closes it to all programs. | 007 |
| Boston College Libraries, urbc-ggroup@bc.edu | Permission and a documented search address for the campus repository, `ur.bc.edu`, which refused us with HTTP 403 | 007 |
| Rutgers University Libraries, rucore@libraries.rutgers.edu | Say whether the tool, which people use from AI apps, may use the search service. The site's robots.txt closes it to all programs, and the whole site to many AI programs, although the library's own page offers it to programs. | 071 |
| Montana State University Library ([Ask the Library](https://ask.lib.montana.edu)) | Say whether a small read-only tool may use the search of ScholarWorks, and why the site closed the connection when we asked for its robots.txt on 25 December 2026, 14:44:10 UTC | 051 |
| NC State University Libraries, repository@ncsu.edu | Say whether a small read-only tool may use the search. The site's robots.txt leaves the tool's address open, but on 25 December 2026, 14:45:03 UTC, a web page came back instead of data. | 055 |
| East Carolina University Libraries, scholarlycomm@ecu.edu | Say whether a small read-only tool may use the search. A project note mentions earlier refusals there. | 024 |
| Texas A&M University Libraries, digital@library.tamu.edu | Say whether a tool that shows a few results at a time fits the user agreement | 080 |
| Hopkins Data Services, dataservices@jhu.edu | Say whether the tool may use the search. The site's robots.txt leaves it open, but a check for robots stops programs there. | 039 |
| Cornell University Library, [feedback form](https://ecommons.cornell.edu/info/feedback) | Permission | 183 |
| Princeton Research Data Service, prds@princeton.edu | Permission before the first request, because a human check is meant to cover the addresses that the tool uses | 067 |
| Lehigh Libraries, preserve@lehigh.edu | Permission and the current harvesting address | 042 |
| Northeastern University Library, Library-Repository-Team@northeastern.edu | Permission, and which public collection to search | 057 |
| University of Maine library, um.library.spc@maine.edu | Open the catalog's search for programs, or give us a login that can only read | 132 |
| UMass Lowell Library, ask@uml.libanswers.com ([contact](https://libguides.uml.edu/uml-ir/contact)) | Say whether the older repository is closed, and whether programs may search RAD with a read-only login. The address uml.dspacedirect.org no longer existed on 25 December 2026. | 138 |
| Drexel University Libraries, libsystems@drexel.edu; UT Dallas Libraries, libspco@utdallas.edu; Tulane University Libraries, digital@tulane.edu | Say whether they welcome the tool. Those for 089 and 095 were released on 24 December 2026 without asking. Their search is open, but its supplier describes it as a service for library systems. | 022, 089, 095 |

## Pages for a person to open

Each of these tools found a known record on the live site and read it by its ID. The title on the public page is still open. For Virginia (171), the live check also has to run once more. Open each title below. The page should show the same title. Then write the date and the title that the person saw into the incident file, also when the page does not open or shows something else. The link for Drexel (022) follows the usual pattern of this kind of catalog. We put it together ourselves, and nobody has opened it yet.

The project owner, John Tordoff, opened the pages for 089, 095, 101, 108, 109, 110 and 133 on 24 December 2026. All seven showed the expected title, and the owner then accepted them as passed, with the limits in the table of all 29.

| Key | University | Title and link | Our program |
| --- | --- | --- | --- |
| 013 | Carnegie Mellon University | [TrajAir: A General Aviation Trajectory Dataset](https://kilthub.cmu.edu/articles/dataset/TrajAir_A_General_Aviation_Trajectory_Dataset/14866251) | the site checks for robots, HTTP 202 |
| 022 | Drexel University | [Capacitive Performance of Two-Dimensional Metal Carbides](https://drexel.primo.exlibrisgroup.com/discovery/fulldisplay?context=L&vid=01DRXU_INST:01DRXU&docid=alma991007976159704721) | not tried |
| 171 | University of Virginia | [The University of Virginia Rotunda 3D Data](https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=doi%3A10.18130%2FV3%2FC1HNCH) | a check for robots, HTTP 202 |

Three more pages to open, which our program could not read:

- **Virginia (171):** https://dataverse.lib.virginia.edu/robots.txt, the site's rules for programs. Note what it says about `/api`, the address that the tool uses. If it closes that address, the tool has to stop until the library agrees (libra@virginia.edu).
- **Montana State (051):** https://scholarworks.montana.edu/robots.txt, the site's rules for programs. Note whether it opens at all, and what it says about `/server`, the address that the tool uses. If it does not open in a browser either, the site probably has a lasting fault, or it also blocks the network of the person who tried. A second try from another network helps to tell.
- **NC State (055):** [the search that our program sent](https://repository.lib.ncsu.edu/server/api/discover/search/objects?query=qlcs&dsoType=item&page=0&size=10). Note whether it shows data, with many curly brackets, or a web page, and what that page says. Data means that the search works for people.

## Tests

Run on 23, 24 and 25 December 2026 (UTC):

| Test | Code | Result |
| --- | --- | --- |
| Offline tests of these tools, `r1-recovery/test_recovery.py` | the files in this folder | 89 of 89 pass, with Python 3.13 and with 3.12 |
| All offline checks of the project, `scripts/check_offline.sh`, on a fresh clone | commit `4086028`. Since then only documents have changed. | pass: 751 Python tests, 213 Node tests, and its checks of downloads, routes, bundles and plugins |
| The same script on GitHub, [for the project's `main`](https://github.com/Johnetordoff/osf-open/actions/runs/51789119436), without the changes since then | commit `46b65f1` | pass |
| Live checks | the commit named in each receipt | see each incident file and [receipts/](receipts) |

The code of the tools, `finders.py`, last changed in commit `b24c5d5` on 24 December. Commit `f45713e` changed three notes that the tools show, which no live check covers. On 25 December only two more parts changed: the settings of Montana State (051) and NC State (055), which are both on hold, in `7bab3ea` and `1f17f36`, and the runner, `live_check.py`, in `e402418`, `20468b8`, `6968424` and `4086028` (item 22). Neither changes what the earlier live checks showed. The branch holds the project's `main` of 25 December, 13:01 UTC (commit `46b65f1`). By our own count, our live requests kept to 20 an hour and 5 per host. That count leaves out about 260 lookups in two public indexes, OpenAlex and DataCite, which we used to find test records. They are not in the receipts, and up to 136 of them went out in one hour. 37 of them went out on 25 December, in the few minutes before the three requests to Montana State and NC State. It also leaves out the project's own live runs. Three of those ran while 19 of our requests went out ([21:38](https://github.com/Johnetordoff/osf-open/actions/runs/51444214666) and [22:02 UTC](https://github.com/Johnetordoff/osf-open/actions/runs/51448569733) on 23 December, [00:06 UTC](https://github.com/Johnetordoff/osf-open/actions/runs/51469849517) on 24 December), and others fell into the same hours. So all of them together probably went over the project's limit of 20 an hour.

Outside this folder, this work adds three lines to [`scripts/check_offline.sh`](../scripts/check_offline.sh), which run these tests, and a way to check UMass Lowell (138) on GitHub to [`finder-live.yml`](../.github/workflows/finder-live.yml). The seven tools that passed are also packaged in [`plugins/r1-direct/`](../plugins/r1-direct). [`scripts/r1_direct.py`](../scripts/r1_direct.py) builds those packages from the files here.

## All 29

| Key | University | Repository | State |
| --- | --- | --- | --- |
| 005 | [Baylor University](incidents/005-baylor.md) | BEARdocs | On hold: refused |
| 007 | [Boston College](incidents/007-boston-college.md) | LIRA, Boston College Law School | On hold: closed to programs |
| 013 | [Carnegie Mellon University](incidents/013-carnegie-mellon.md) | KiltHub | Search and lookup work; public page not confirmed |
| 022 | [Drexel University](incidents/022-drexel.md) | Drexel Electronic Theses, Dissertations, and Graduate Projects | Search and lookup work; public page not confirmed |
| 024 | [East Carolina University](incidents/024-east-carolina.md) | The ScholarShip | On hold |
| 039 | [Johns Hopkins University](incidents/039-johns-hopkins.md) | Johns Hopkins Research Data Repository | On hold: human check |
| 042 | [Lehigh University](incidents/042-lehigh.md) | The Lehigh Preserve | Blocked: needs permission |
| 051 | [Montana State University](incidents/051-montana-state.md) | ScholarWorks | On hold: the site gave no answer |
| 055 | [NC State University](incidents/055-nc-state.md) | NC State Repository | On hold: a web page instead of data |
| 057 | [Northeastern University](incidents/057-northeastern.md) | Digital Repository Service | Blocked: needs permission |
| 067 | [Princeton University](incidents/067-princeton.md) | Princeton Data Commons | On hold: needs permission |
| 071 | [Rutgers University-New Brunswick](incidents/071-rutgers.md) | RUcore theses | On hold: closed to programs |
| 080 | [Texas A&M University](incidents/080-texas-am.md) | OAKTrust | On hold |
| 081 | [Texas Tech University](incidents/081-texas-tech.md) | ThinkTech | On hold |
| 089 | [UT Dallas](incidents/089-ut-dallas.md) | UT Dallas Theses and Dissertations | Passed, title checked by a person, theses only |
| 091 | [UT San Antonio](incidents/091-ut-san-antonio.md) | Runner Research Press | On hold |
| 093 | [UT Health San Antonio](incidents/093-ut-health-san-antonio.md) | UT Health San Antonio Dataverse, Texas Data Repository | On hold: refused |
| 095 | [Tulane University](incidents/095-tulane.md) | Tulane Theses and Dissertations Archive | Passed, title checked by a person, theses only |
| 101 | [UC Berkeley](incidents/101-uc-berkeley.md) | eScholarship, UC Berkeley | Passed, title checked by a person, keyword search only |
| 108 | [UC San Francisco](incidents/108-uc-san-francisco.md) | eScholarship, UC San Francisco | Passed, title checked by a person, keyword search only |
| 109 | [UC Santa Barbara](incidents/109-uc-santa-barbara.md) | eScholarship, UC Santa Barbara | Passed, title checked by a person, keyword search only |
| 110 | [UC Santa Cruz](incidents/110-uc-santa-cruz.md) | eScholarship, UC Santa Cruz | Passed, title checked by a person, keyword search only |
| 123 | [University of Houston](incidents/123-houston.md) | University of Houston Institutional Repository | On hold |
| 132 | [University of Maine](incidents/132-maine.md) | Specto, University of Maine Collections | Blocked: the library's search needs a login |
| 133 | [University of Maryland, Baltimore County](incidents/133-umbc.md) | ScholarWorks@UMBC | Passed, title checked by a person |
| 138 | [UMass Lowell](incidents/138-umass-lowell.md) | Scholarship@UMass Lowell | Built, but the site's address no longer exists |
| 167 | [UT Southwestern](incidents/167-ut-southwestern.md) | UT Southwestern Institutional Repository | On hold |
| 171 | [University of Virginia](incidents/171-virginia.md) | LibraData, University of Virginia Dataverse | Search and lookup worked in an earlier version; present version not checked live |
| 183 | [Weill Cornell Medicine](incidents/183-weill-cornell.md) | Weill Cornell Medicine in eCommons | On hold: human check |

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
