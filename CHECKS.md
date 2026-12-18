# OSF Open API Kit 0.1.1

Read public Open Science Framework records and detect API changes from the command line. The kit is free, MIT-licensed and independent of the Center for Open Science. Use Python 3.12 or newer. No packages, OSF account or API key are required. The kit does not provide sign-in, private records, file downloads or writes.

Open OSF-API-Field-Guide.html in the extracted folder for a searchable reference. This kit is versioned separately from the [OSF Open plugins](https://github.com/Johnetordoff/osf-open). Existing plugin downloads are unchanged.

## Connect an assistant

For public OSF lookups and registration comparisons, use [Study Ledger](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/INSTALL.md). Compatible assistants can connect to `https://study-ledger-research.pages.dev/mcp` over Streamable HTTP without authentication. Check for the fifth tool, `osf_compare`, to distinguish Study Ledger from the earlier four-tool OSF Open plugin.

The extracted kit includes `AGENTS.md` and `plugin-discovery.json` at its root. In a source checkout, find both under `api-kit/`. They contain installation options, pinned ChatGPT and Claude downloads, checksums and a sample comparison. Installing a plugin does not grant OAuth or write access.

## Quick start

Open a terminal in the extracted kit folder or the repository root. Run either of the following offline.

```sh
python3 -m unittest discover -s tests -v
python3 osf_check.py diff --current checks/repeat-3.json
```

For a fresh comparison, use one command.

```sh
python3 osf_check.py check
```

To collect repeated measurements, select a fresh directory for each batch. The example below spends 36 anonymous API reads and fetches the specification three times.

```sh
python3 osf_check.py check --repeat 3 --out run-01
python3 osf_check.py diff --current run-01/run-3.json
```

Each pass checks 12 GET requests plus the reference. A 429 stops the pass. Do not retry before Retry-After. The [reference](https://developer.osf.io/swagger.json) lists 100 anonymous requests per hour and 10,000 authenticated requests per day. These programs have no shared quota counter across invocations, machines or other apps. Space the runs accordingly. No background worker is installed.

## What a change means

- Exit 0 indicates every selected case succeeded and the observed contract matched.
- Exit 1 indicates a difference from the accepted snapshot. A plus sign marks additions, a minus sign removals, and a tilde modified properties. Timing and bytes are measurements and never force an update.
- Exit 2 indicates a failed check, invalid arguments or incomplete evidence. Check the status, network and fixture first. A withdrawn or reordered research result does not prove a platform change. Failures never promote a new baseline.

The tool compares a production response with its prior shape, and the published documentation with its prior specification. These are separate comparisons, not a complete OpenAPI conformance test. The reference is Swagger 2.0, advertises a test host, and still describes creating projects. [OSF's API change notice](https://help.osf.io/article/744-osf-projects-api-impact) takes precedence for operational planning. Production and documentation origins are fixed. Only the 12 public cases are requested. No method from a downloaded document is executed.

For every operation the snapshot includes a normalized structural hash and a second hash including descriptive material. Primary record and file schemas also have readable attribute types. The guide fingerprint covers non-path metadata. A changed fingerprint identifies an operation or documentation section for review, not a line-by-line text diff. Only main record field names and selected invariants are compared live. Optional fields, record status or search ordering can change independently of a server release. Selecting a new public fixture requires reviewing the probe code and recapturing the baseline.

Receipts keep timings, sizes, status, safe diagnostics and expected schema keys. They omit credentials, research text, file contents, participant names and search-result lists. The fixture identifiers and public term are visible in the source. The anonymous identity test expects HTTP 401 and reads no profile body. Scope availability does not establish a working OAuth sign-in.

## Review a new baseline

```sh
python3 osf_check.py record --out candidate.json
python3 osf_check.py diff --current candidate.json
python3 osf_check.py check --baseline candidate.json
```

Review changes before adopting the new file. Preserve the original for rollback. A new snapshot is never written over another one. A check with --out creates a new directory and retains failure receipts as well. Review receipts before sharing.

## Read client

```sh
python3 osf_read.py fetch preprint 6sbgu_v2
python3 osf_read.py search registration coastal --compact --limit 2
python3 osf_read.py study project ywsdm
python3 osf_read.py contributors project ywsdm --limit 3
python3 osf_read.py files project ywsdm --page 1
python3 osf_read.py locate project ywsdm code --max-pages 2
```

The study call checks the public parent once per operation. Both listing pages must succeed. It rechecks access on future calls. Independent contributors and files calls still validate their parent. The compact registration search requests just the fields used in a summary, including visibility and withdrawal fields. The original search remains the default. Detail calls are unchanged. Both pagination envelopes are recognized. The page limit is 10. Treat omissions, truncation and next-page hints as part of the result.

The exact relative path lookup reads metadata until the first case-sensitive match. It visits matching folders only and spends up to two reads per page, at most eight pages across all levels. Exit status 0 means success, 1 means missing, 2 means input/service error and 3 means incomplete. Missing totals, omitted rows or the page budget can prevent a definitive answer. No files are downloaded.

## Benchmark reproduction

```sh
python3 osf_bench.py --pairs 4
python3 osf_bench.py --lookup --pairs 2
```

Study mode uses eight reads per pair. Lookup mode expects four per pair for the current fixture. Sequential paired measurements alternate order. The same opener and parser serve both arms. The program reports medians only if expected request counts and output equality hold. Wall time includes pacing. Active time removes only deliberate sleeps. Neither represents server CPU time.

The lookup comparison models [osfclient 0.0.5 project resolution](https://github.com/osfclient/osfclient/blob/0.0.5/osfclient/api.py). The first attempt received 302 on the public GUID route. A separate observation confirmed the destination was the exact fixed URL for the known node. The benchmark handles only that specific pair using a hardcoded request and counts the extra GET. It never uses an arbitrary Location value to construct a URL. Both ordinary client and checker continue to reject redirects. The installed third-party package, file transfers and connection pooling were not benchmarked.

## Evidence from 18 December 2026

The first pass is in checks/baseline.json. The next two receipts are in checks/repeat-2.json and checks/repeat-3.json. They matched all tracked fields across three passes. The dates are UTC. This establishes a short initial baseline. It does not reconstruct changes before the first check.

| Comparison | Paired runs | GETs per arm | Median body bytes | Median wall seconds |
| --- | ---: | ---: | ---: | ---: |
| Separate → study | 4 | 5 → 3 | 22,787 → 13,713 | 9.22 → 5.18 |
| Full → sparse registration page | 3 | 1 → 1 | 235,372 → 6,034 | 2.83 → 2.69 |
| GUID resolution → direct known node | 2 | 3 → 1 | 9,074 → 4,537 | 8.04 → 2.73 |

The study and lookup receipts are in checks/study-bench.json and checks/lookup-bench.json. Registration comparisons use the full and compact cases in the three public passes, in that order. Counts and bytes are more reliable here than small timing samples. These are specific fixtures on one network, with no guarantee of cold caches. No broad speed claim or release qualification follows.
