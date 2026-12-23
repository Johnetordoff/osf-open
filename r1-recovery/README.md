# R1 repository recovery

Finders for the R1 universities whose own repository had no verified Finder on 21 December 2026. Each one searches the university's repository directly, not an index of it, and re-checks one exact record.

- [RECONCILIATION.md](RECONCILIATION.md): how the list of 29 compares with the tracker and the live directory, and where each university stands.
- [incidents/](incidents): one file per university with the failure, evidence, root cause, correction and live result.
- [receipts/](receipts): every live request, with its time, address and answer.

## Use one

You need Python 3.12 or later. Nothing else is installed.

```sh
python3 r1-recovery/finders.py          # list the universities
python3 r1-recovery/finders.py 013      # run one as a local MCP server
```

Each server has two read-only tools: search, and lookup of one record. Citation, comparison and draft tools wait until the university passes its live check.

When a repository refuses, throttles or shows a check for robots, the server stops asking it for at least an hour. The three University of California servers share eScholarship's limit of two requests a minute. They keep the count in one small file in your cache folder, with times only.

## Test

```sh
python3 r1-recovery/test_recovery.py    # offline, made-up records
python3 r1-recovery/live_check.py       # show the last live result of each university
python3 r1-recovery/live_check.py 013   # check one live, 4 requests
```

A live check passes only when one run finds a known record by search, reads the same record by its ID, moves on by one page, and sees the same title on the public page. Anything else is reported as no pass.

The runner keeps to 20 requests an hour and 5 per host. It stops at the first refusal, throttle or challenge page, rests that host for at least an hour, and never retries. Add `--wait` to check several universities in turn as the limits allow.

The servers and the live check send the same client name, `research-metadata-check/1.0`, so a pass holds for the tool that people run. The name is set at the top of [finders.py](finders.py). After changing it, check every university again.

## Change a university

Settings are in [campuses.json](campuses.json).

- `hold` keeps both the server and the live check from contacting the repository. Remove it only when the owner or the library has cleared it, and say so in the incident file.
- `landing_needs_a_person` means that the site shows programs a check for robots on its record pages. The runner does not open them, so a person has to compare the title.
- `terms` is shown in the tool's description, because the library asks that of every app.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
