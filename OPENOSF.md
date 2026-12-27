# OpenOSF 0.1.0a1

**Test build for OSF file workflows · 18 December 2026**  
Requires Python 3.12 or newer. The core has no third-party runtime dependencies. Use a fresh directory when trying public examples so existing local configuration cannot supply a token.

## Try one file

In the source checkout, build the artifacts with `python3 -I -B scripts/build_openosf.py`. The downloadable kit already has them. Run these commands from its extracted root.

```sh
python3 -I dist/openosf/openosf.pyz --version
python3 -I dist/openosf/openosf.pyz -p ezcuj geturl OSC2012.pdf
python3 -I dist/openosf/openosf.pyz -p ezcuj fetch -U OSC2012.pdf
```

The last command writes a public PDF. The tested snapshot was 216,945 bytes with SHA-256 `2450eb9ff3db92a1bff370368b0552b270bd4b5ca0745b773c37d2662f94df8e`. Record changes separately. If your network requires a trusted system proxy, place `--trust-env` before the command verb.

## Install beside existing tools

```sh
python3 -m venv .venv
.venv/bin/python -I scripts/install_openosf.py --compat
.venv/bin/openosf --version
.venv/bin/osf --version
.venv/bin/python -I -m osfclient --help
```

Omit `--compat` for the native command alone. On Windows the environment’s executables are under `.venv/Scripts/`. This installer checks local wheel hashes, refuses conflicts and uses no network. To roll back, switch scripts to the prior interpreter and remove the dedicated virtual environment only after confirming it holds no data. Keep completed exports and manifests.

```python
from openosf import OSF  # The compatibility install also accepts from osfclient import OSF

with OSF() as client:
    project = client.project("ezcuj")
    item = project.storage().resolve("OSC2012.pdf")
    print(item.html_url, item.size, item.hashes.get("sha256"))
```

Use `storage.files` to walk files and `storage.resolve(path)` for a direct lookup. Use `file.write_to(binary_stream)` for a stream you own. For resumable transfers, `file.resume_to(partial_stream, etag=strong_validator)` needs a separately held partial file and a verifiable response. For ordinary downloads, `fetch` stages bytes before replacing a local file. The standard-library transport does not emulate Requests internals. Avoid private model fields or reusing signed download links.

## Look up several view links

In a checkout containing this change, pass several paths to `geturl` to read
each directory once during the command. Use one project and storage provider
per batch. The example uses placeholder paths.

```sh
python3 -m openosf -p ID geturl data/a.csv data/b.csv images/map.png
python3 -m openosf -p ID --json geturl data/a.csv data/b.csv
```

The command prints one link or one JSON record per input, preserving order
and duplicates. It checks the whole batch before printing. If a path is missing
or a link fails validation, the command exits with an error and prints no links.
Use `--provider` before `geturl` to treat provider-like folder names literally.

For a Python script with an existing project, use storage-relative paths.

```python
store = project.storage()
links = store.view_links(["data/a.csv", "data/b.csv", "images/map.png"])
```

This reads metadata without downloading file bodies. Each call opens its own
short batch and discards its directory indexes on success or failure. Avoid
nesting it inside `store.bulk()`. For a fresh view after changes, start a new
call. Use smaller batches if the directory listings are large.

## Migrate a script

| Workflow | Invocation after installation |
|---|---|
| Configure a project | `openosf init` or supply `-p ID` before each verb |
| List one project | `openosf -p ID ls` or `openosf -p ID list --long` for CSV |
| Read one storage | `openosf -p ID --provider osfstorage geturl folder/file.csv` |
| Download one file | `openosf -p ID fetch -U folder/file.csv local/file.csv` |
| Export a subset | `openosf -p ID clone --folder data --include '*.csv' --manifest -U export` |
| Export files, children and supplemental metadata | `openosf -p ID clone --manifest --components --supplement -U export` |
| Recheck the local manifest offline | `openosf clone --verify-manifest export` |
| Inspect an upload plan offline | `openosf -p ID upload -r --dry-run --exclude '*.tmp' data/ dataset` |

Use separate destinations for different export selections. A file manifest covers the files recorded in it. Read the failure and exclusion records before treating an export as complete. Wiki history, logs and metadata can be incomplete or unavailable and do not recreate an OSF project.

Recursive uploads skip every `.openosf-record/` directory by default, including those in child projects. Review the exported metadata, logs and wiki history before deliberately including them with `upload --include-supplement`. This flag is also required when selecting a file or directory within the history directly. Check the plan with `--dry-run` first. Manifests remain blocked, so use `--exclude '.openosf-manifest.jsonl'` for a recursive upload of a clone with a manifest.

The compatibility layer includes `osf`, `ls`, `rm`, `python -m osfclient` and common Python imports. Production reads use CLI settings, then `OSF_PROJECT`, `OSF_USERNAME`, `OSF_TOKEN` and finally the current directory’s `.osfcli.config`. Do not store new secrets in files or pass tokens as command arguments. Test profiles ignore production credentials and require explicit project IDs. Official hosts use bearer credentials. Password prompts and `OSF_PASSWORD` are disabled on these hosts. For machine output place `--json` before the verb. The client emits versioned JSON lines and keeps progress on stderr. Exit codes are 0 for success or help, 1 for operation failure, 2 for usage errors and 130 for interruption.

## Writes and transition safeguards

An upload or single-file removal requires `--allow-write` before the verb, a credential for the chosen profile, sufficient verified scope and role, a matching advertised endpoint, and a permitted date. The Python equivalent uses `OSF(token=token, allow_write=True, profile=profile)`. Recursive `upload -r` includes the source directory, while a trailing slash copies its contents. `-U` skips matching hashes and `-f` forces replacement. `remove` and `rm` accept a file only. Stage changes in an authorized disposable project first. Do not retry an uncertain mutation until you reconcile the destination, ID, digest and version.

The client rejects new official project and component creation and blocks official project content changes from 19 February 2027 UTC. Existing permitted reads continue. No fallback redirects a failed write to another server, repository or provider. Administrative exceptions are outside this file client. See the [API transition](https://help.osf.io/article/744-osf-projects-api-impact), [add-on rules](https://help.osf.io/article/728-add-ons) and [FAQ](https://help.osf.io/article/725-faqs).

## Validate the alpha

```sh
python3 -B -m unittest discover -s client_tests
python3 client_tests/expand_policy.py --jsonl | python3 -B -m client_tests.test_transport_matrix > decisions.jsonl
python3 client_tests/expand_policy.py --check decisions.jsonl
python3 -I -B scripts/check_openosf.py --profile uat1
```

Only the last command contacts a live server. Choose `production` for the public PDF or `test` for API discovery. CLI reads and public checks retry a short 429 once within their budget, honor longer deadlines by reporting them, and never replay writes. The Python session offers `retry_throttled_reads=True`. Synthetic results and HTTP 503 cannot satisfy live acceptance.

The separate `--private-write` check is restricted to `uat1` or `test`. It requires that deployment’s `OPENOSF_UAT1_` or `OPENOSF_TEST_` variables ending in `TOKEN`, `USER_ID`, `SANDBOX_ID` and `SENTINEL_SHA256`. Use an approved disposable private project administered by the expected account with exactly one file named `openosf-sentinel.txt`. The check verifies that file, creates a unique test object, tests conflicts and updates, independently fetches, removes its own object, and checks the inventory. Interrupted or uncertain results require manual reconciliation of the reported test object. Browser verification and live OAuth are separate steps.

For anonymous API Kit, OSF Open and Study Ledger use [PUBLIC-CLIENTS.md](PUBLIC-CLIENTS.md). In a checkout `python3 -I -B scripts/build_public_clients.py` builds the separate anonymous distribution. In the kit extract `dist/openosf-public.zip` and start in its `openosf-public` directory. Pinned public downloads and hosted workers remain unchanged.

### Measured limits

The recorded 30-pair synthetic comparison with [osfclient 0.0.5](https://pypi.org/project/osfclient/0.0.5/) used equal data and cold sessions. The 100-folder target requiring 105 GETs previously took 6. With 1 ms injected per GET the median fell from 125.91 ms to 7.66 ms. A single folder took 6.73 ms versus 6.92 ms. At zero delay the single-folder median rose from 0.024 ms to 0.052 ms. The original client’s favorable last-folder case was also faster at zero delay. The small-job target is still open.

Offline workloads covered 10,000 downloads, 1,000 uploads and generated streams through 4 GiB plus one byte. A matching rerun moved zero payloads and a one-file change moved one. The [benchmark data](tests/receipts/benchmark-20261218.json) includes raw samples. Run `python3 -B client_benchmark.py --reference /path/to/extracted/engineering-kit --bulk --large` on POSIX to repeat it with the original pinned kit.

This build has public-read evidence on production and UAT1. The separate test host returned 503. Live authenticated private writes, real OAuth consent, provider-specific operations, multi-platform parity and hosted plugin deployment remain unverified. Use `scripts/check_evidence.py` to validate scoped JSON plan and observation arrays for an exact commit. It checks declared evidence and freshness, requires a live origin and positive request count for a live pass, and replaces an optional checkpoint only on a complete run. Keep the underlying receipts for independent review.
