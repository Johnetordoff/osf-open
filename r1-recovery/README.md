# R1 repository recovery

Search tools (Finders) for the research repositories of 29 universities. All 29 are on the project's list of 187 top research universities (R1), and on 21 December 2026 the project's tracker, [issue #104](https://github.com/Johnetordoff/osf-open/issues/104), still counted them as open, which means not finished.

State on 25 December 2026, 14:45 UTC, with the project owner's decisions up to then:

- **7 passed**: 089, 095, 101, 108, 109, 110, 133. A known record is found, the exact lookup gives the same record, and page 2 moves on. These sites do not show the title on the public page to a program, so the project owner opened it and accepted that as the last step. `live_check.py` still prints `no pass` for them, because it counts only what a program saw. Limits: 089 and 095 cover theses only. 101, 108, 109 and 110 search only an item's own keywords. 101 uses eScholarship instead of Dryad.
- **2 more work on the live site**, but a person still has to compare the title: 013, 022.
- **1 found and read a known record in an earlier version** of the tool. The present version still needs its live check: 171. For Virginia (171), a person should first read the site's rules for programs.
- **1 is built, but its site is gone**: 138. On 25 December 2026 the address of UMass Lowell's older repository no longer existed.
- **15 are built and on hold**, so nothing is sent: 005, 007, 024, 039, 051, 055, 067, 071, 080, 081, 091, 093, 123, 167, 183. The project owner allowed one live check each for Montana State (051) and NC State (055) on 25 December 2026. Neither passed: the connection to Montana State's site was closed without an answer, and NC State's site answered the search with a web page instead of data.
- **3 have no tool yet**: 042, 057, 132. The first two need the library's permission, and the third a login.

Each tool asks the site that holds the records, never an index of it. Some cover less than all of a university's research:

- **Another source than the listed repository:** the Law School's repository for Boston College (007), the library catalog for Drexel (022), eScholarship instead of Dryad for UC Berkeley (101) and the older of two repositories for UMass Lowell (138).
- **Theses only:** Drexel (022), UT Dallas (089) and Tulane (095), through the open search of their library catalogs, and Rutgers (071).
- **Data only:** Johns Hopkins (039), Princeton (067), UT Health San Antonio (093) and Virginia (171).

One kind of search is narrow: for the four University of California campuses (101, 108, 109 and 110), it looks only at an item's own keywords. Some items have none, 13% at UC Santa Cruz, and a search cannot find those.

More here:

- [RECONCILIATION.md](RECONCILIATION.md): how the list of 29 compares with the tracker and the live directory, where each university stands, and who can unblock what.
- [incidents/](incidents): one file per university with the failure, evidence, root cause, correction and live result.
- [receipts/](receipts): every live request of this work to a repository or library, with its time, address and HTTP status. Our lookups in two public indexes are not kept there, and neither are eight requests that tested the packaged tools for 089, 095, 101 and 133 before the release on 24 December ([#159](https://github.com/Johnetordoff/osf-open/pull/159)). An entry with `"finder": null` is a single request outside the check of a tool. We sent most of them by hand, and `live_check.py --robots` writes one when it reads robots.txt. No check ran there, so its `checks` all say `false`, and the incident file says what came back. Addresses of public pages are kept without the part after the question mark, except in two early entries, for Rutgers (071) and Virginia (171). At eScholarship, four early checks without a `pages` entry, two for 108 and one each for 109 and 110, say that page 2 passed. That proves nothing, because the check asked for the same first records again.

## Use one

You need Python 3.12 or later and an AI app that can use outside tools over MCP (Model Context Protocol), such as Claude Desktop. Nothing else is installed, and no key is needed.

```sh
python3 r1-recovery/finders.py          # list the universities
python3 r1-recovery/finders.py 133      # run one as a local MCP server
```

The second command prints nothing and waits for the app. To let your app start it, add it to the app's settings with the full path on your computer. [Connect your tools](../docs/plugins/README.md#connect-your-tools) shows where.

```json
{"mcpServers": {"umbc": {"command": "python3", "args": ["/full/path/osf-open/r1-recovery/finders.py", "133"]}}}
```

Each server has two read-only tools: search, and lookup of one record. Citation, comparison and draft tools, licenses and lists of files are still left out, also for the seven that passed. General messages and warnings come in the project's six languages, if the app asks for one. What a tool says about its own repository is in English only, and so are two general messages: that a university is on hold, and that results are counted but none could be shown.

When a repository refuses, throttles or shows a check for robots, the tools on your computer stop asking it for at least an hour, also after a restart. The four servers that use eScholarship (101, 108, 109 and 110) share its limit of two requests a minute. Both counts are kept in one small file in your cache folder, with host names and times only. The copies of the seven released tools in [Open Scholarship Finders](../claude/open-scholarship-finders-scripts/README.md) use the same file.

## Test

```sh
python3 r1-recovery/test_recovery.py    # offline, made-up records
python3 r1-recovery/live_check.py       # show the last live result of each university
python3 r1-recovery/live_check.py 133   # check one live, usually 3 or 4 requests
python3 r1-recovery/live_check.py --robots 133   # read robots.txt first and keep to it
```

UMass Lowell (138) can also be checked on GitHub: open [Finder live checks](https://github.com/Johnetordoff/osf-open/actions/workflows/finder-live.yml), choose **Run workflow** and enter `recovery-138`. The log shows the new receipt. Copy it into [receipts/](receipts). On 25 December 2026 this check found that the site's address no longer exists, so run it again only if the library says that the site is back. The others are not offered there, because GitHub starts each run without the requests that were counted before.

A live check passes only when one run finds a known record by search, reads the same record by its ID, moves on by one page, and sees the same title on the public page. Page 2 has to hold exactly the records that come next, so the check compares it with a longer first page. Every answer of eScholarship starts with the first record. There, page 2 has to bring ten new records, or as many as are left. The receipt keeps the IDs of each page under `pages`.

| It prints | Meaning |
| --- | --- |
| `PASS` | All of that worked in the run at the time shown |
| `no pass` | Something was missing, and the line says what |
| `not run` | This tool's check has sent nothing: nobody has started it, the limits leave no room, the host rests, or, with `--robots`, the site's robots.txt could not be read or does not allow the check. The list of all universities also gives the reason for those on hold or without a tool. Requests sent by hand, requests for robots.txt and runs of an earlier tool do not show there. They are in `receipts/` and in the incident file |
| `skipped` | You named a university that is on hold or has no tool |
| `waiting` | With `--wait`: the limits leave no room yet |
| `with an earlier version` | The tool, its settings or the rules of the check have changed since, so check it again |

Some sites check for robots on their record pages, and some library catalogs build those pages in the browser. A program cannot read the title there, so such a run ends as `no pass` with only the title missing. A person then opens the page in a browser and compares the title. The project owner decides whether that completes the check, and did so for seven on 25 December 2026. Write the date and the title that the person saw into the incident file.

The runner keeps to 20 requests an hour and 5 per host. It stops at the first refusal, throttle or challenge page, rests that host for at least an hour, and never retries. Add `--wait` to check several universities in turn as the limits allow. The limits count the requests in `receipts/` of one checkout. The project shares one limit of 20 an hour, and the runner cannot see the requests of other live tests. So look at the project's [Actions page](https://github.com/Johnetordoff/osf-open/actions) first, and start nothing while another live test is running.

The runner reads robots.txt only with `--robots`. Then it asks the tool's host for the file, once in a run and only if the whole check can follow. It sends nothing to an address that the file closes, and it stops if the file asks for a longer pause than the tool keeps. It reads the file as the standard (RFC 9309) says, and most doubts count as closed. But it can misread a file with mistakes in it, and it does not show or keep the text. So read the file yourself once before the first live check of a site, and write what it says into the incident file. If it closes the address that the tool uses, put the university on hold and ask the library first. If the site does not show the file to a program, go on only where the site itself offers the tool's address to other people's programs, as Virginia (171) and eScholarship (101, 108, 109 and 110) do. Leave out `--robots` for these five, because the runner would stop there. Otherwise put the university on hold too.

The servers and the live check send the same client name, `research-metadata-check/1.0`, so a pass holds for the tool that people run. The name is set at the top of [finders.py](finders.py). After changing it, check every university again.

## Change a university

Settings are in [campuses.json](campuses.json). A server that is already running keeps its old settings until it starts again.

- `hold` keeps both the server and the live check from contacting the repository. Remove it only when the project owner lifts the hold, for example after the library gave permission, and say so in the incident file.
- `blocked` says why there is no tool.
- `landing_needs_a_person` says why a program cannot read the title on the public page. The runner does not open that page.
- `terms` is shown in the tool's description, because the library asks that of every app.
- `note` is shown with every search, where a result needs a warning.
- `samples` are the two searches of the live check. The first has to find the record that is named with it. Choose one that finds at least two records. The check uses the second only when the first finds too few for a second page: one, or up to ten for the four eScholarship tools. It does not compare the record named with the second. The second search takes one request more, so with `--robots` a check can need six requests to one host. Only five fit in an hour, so it then ends as `no pass`.
- `interval` is the pause between any two requests in milliseconds, where a site asks for one. Without it, a tool keeps to one request every 2.2 seconds, but after a break two can leave together. The four eScholarship tools (101, 108, 109, 110) differ: only the live check waits that long. On one computer they share two requests a minute, at least four seconds apart.

The project's [plugin index](../plugin-index/README.md) copies the words in bold at the top of the incident files. After changing them, run `python3 scripts/build_master_plugin_index.py` from the top folder of the project. Otherwise the project's offline checks fail.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
