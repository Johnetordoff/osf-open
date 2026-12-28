# Open Scholarship Framework · Publishers

## User-approved product lineup (2026-12-20)

For each supported provider, preserve the existing read-only **Finder for [provider]**, offer a separate authenticated **Publisher for [provider]**, and eventually a combined **Finder & Publisher for [provider]** composed from shared adapters. Independently usable; optional Study Ledger project link. Do not prompt for write authorization during Finder use, install, or metadata preparation. Combined editions do not inherit write visibility or tokens.

The five original betas prepare a local publication packet for OSF Preprints, OSF Registrations, Zenodo, Harvard Dataverse and Figshare, checks explicitly supplied rights/contributor/destination confirmations, and guides the author to the official submission workflow. It has **no network or write tools**. No claim of authenticated deposit, native end-to-end qualification, automatic Study Ledger linking, or provider acceptance. User review is required; synthetic data only in tests.

## What is here

| Part | What it does | State |
| --- | --- | --- |
| [`publisher_core.py`](publisher_core.py), [`build.py`](build.py) | Five local preparation betas for OSF Preprints, OSF Registrations, Zenodo, Harvard Dataverse and Figshare. No network. Identities unchanged. | Private beta |
| [`deposit/`](deposit) | Shared deposit code for Dataverse, InvenioRDM, Figshare and Dryad, plus an offline deposit sheet for every other destination | Tested offline only. Live drafts are switched off |
| [`r1/`](r1/README.md) | Surveyed deposit routes for the 187 R1 universities and one generated Publisher per campus | Private beta |

## The deposit tool

```sh
cd publishers
python3 publish.py find yale                       # search the directory, no network
python3 publish.py new 187-3a5d0072cd84 --out packet.json
python3 publish.py check packet.json --file data.csv
python3 publish.py sheet packet.json --file data.csv --out my-deposit
python3 publish.py --lang ar --help
```

It needs Python 3.12 or later and nothing else. `new` also accepts the private draft that the Study Ledger publishing gateway downloads. `sheet` works for every destination. It writes one page that needs no script or connection, in English, Spanish, French, Arabic, Russian or Simplified Chinese, along with the details as JSON and a `SHA256SUMS` file. The translations come from software and have not been checked by native speakers. Titles, names and other research text are never translated.

`draft`, `resume`, `reconcile`, `verify`, `status` and `submit` talk to a repository. **They refuse every live repository** until [`deposit/qualification.json`](deposit/qualification.json) names its origin, and that file is empty. `--sandbox` uses the official test sites of Dataverse, Zenodo and Dryad with a test account. Figshare has no public one.

### State contract

`local_review -> create_requested -> draft_created -> uploading -> draft_verified -> submit_requested -> submitted`

- **Two approvals.** Creating a private draft needs the code that a first run prints. Submitting it needs a second code, which a person types at a terminal. There is no flag for it. A code covers one exact payload, file list, destination and draft, so any change voids it.
- **One attempt.** Every write is recorded in a private receipt before it is sent. Nothing is retried. After a timeout, dropped connection or server error the state is `needs_reconciliation`, and only reading the repository moves it on.
- **Read back.** Title, authors, license, access, embargo, file names, sizes and checksums are compared with the repository's copy. A value the repository doesn't report is shown as not confirmed, never as a match. The draft is read again right before submission.
- **Files.** Links, folders, duplicate names and likely credential files are refused. Bytes are hashed at the scan and again as they are sent.
- **Tokens.** Typed at a hidden prompt or taken once from `OSF_PUBLISHER_TOKEN`. They go in one header to one allow-listed HTTPS origin, never to a redirect or the Figshare upload host, and never to a file, message or log.
- **Terms.** The author confirms rights, contributors, destination, sensitive data and fees. License choices come from the repository's own list where it has one.
- **Submitted is not published.** The tool reports a review queue as a review queue. `ledger` writes a small file for Study Ledger with a DOI only once the repository reports the record as published.

| Adapter | Draft | Embargo | Restricted files | Final step |
| --- | --- | --- | --- | --- |
| Dataverse | Dataset in a named collection, files kept in their original format | File embargo | Yes | Submit for review, or publish |
| InvenioRDM | Draft record | Yes | Yes | Community review, or publish |
| Figshare | Private article | File embargo | No, use the website | Publish, which starts review where the institution curates |
| Dryad | In-progress dataset, CC0-1.0 only | No | No | Submit for curation |

### Test-site trials

[`trial.py`](trial.py) creates one private draft of made-up data on an official test site, stops before the second file, resumes from the receipt and reads everything back. It has no code that submits or publishes. Run it on a computer, or start the [Publisher test-site trial](https://github.com/Johnetordoff/osf-open/actions/workflows/publisher-test-site.yml) on GitHub. The GitHub run needs a token of a test-site account in the repository's Actions secrets, as `DATAVERSE_DEMO_TOKEN`, `ZENODO_SANDBOX_TOKEN` or `DRYAD_SANDBOX_TOKEN`. Never store a token of a live repository there.

```sh
python3 trial.py dataverse --collection my-trial
python3 trial.py zenodo
python3 trial.py dryad
```

Dryad's sandbox needs a test ORCID iD from sandbox.orcid.org, not a real one. Its [sandbox page](https://sandbox.datadryad.org/sandbox) explains the sign-in, and [My account](https://datadryad.org/help/account/management) creates the API account and token. A token lasts 10 hours. Dryad gives no checksum for a draft, so its trial compares each file's name and size only.

| Test site | Date | What was shown | Source |
| --- | --- | --- | --- |
| Zenodo sandbox | 2026-12-25 | Private draft created, file sent and read back as a match with `publish.py`. Resume and submit not tried | Reported by the owner. No run log |
| Dataverse demo | | Not run. Skipped by the owner on 2026-12-27 | |
| Dryad sandbox | | Not run | |

### Before a live repository can be switched on

1. Run a synthetic draft, upload, readback and resume on that platform's official test site, with its owner's account. Record the date, commit, software version and result.
2. Check that the campus permits deposits through the API for its depositors, and record where it says so.
3. Add the origin to `qualification.json` in a reviewed pull request. An actual research deposit still needs its author's approval of that deposit.

## Provider plan

| Provider | Standalone Publisher next step | Combined edition |
| --- | --- | --- |
| OSF Preprints | Verify eligible community, API submission support and exact OAuth scope; synthetic sandbox if authorized, respect moderation and content policy. [Author guide](https://help.osf.io/article/376-preprints-home-page) | After both separate components qualify |
| OSF Registrations | Verify authorized draft registration API and exact schema, review irreversible submission, embargo and moderation; sandbox only. [Author guide](https://help.osf.io/article/330-create-a-preregistration) | After both separate components qualify |
| Zenodo | Reuse `addons/zenodo/sandbox_deposit.py` for authorized sandbox fixture only; implement per-user scoped draft + separate final confirmation; never use sandbox credentials in production. [API](https://developers.zenodo.org/) | After both separate components qualify |
| Harvard Dataverse / other Dataverse instances | Qualify institution-specific role and dataset creation/upload/release API; restrict each authorized installation. [API](https://guides.dataverse.org/en/latest/api/native-api.html) | Planned per eligible instance |
| Figshare | Verify account/article creation, file upload and publication permissions. [API](https://docs.figshare.com/v2/) | Planned |
| Dryad, Mendeley Data, PANGAEA | Investigate official deposit routes, author eligibility and charges first; zero-cost only, manual guided handoff if supported, otherwise hold | Not until actual write support qualifies |
| arXiv, bioRxiv, medRxiv and institutional repositories | Verify official author submission workflow and API availability per source. Public search, DataCite, Europe PMC or index access is not a write route. No unsupported or paid deposits. | Hold until eligible |
| OpenAIRE, DataCite and other indexes | Do not mistake indexing/DOI lookup for a deposit API. Link to actual eligible destination. | No direct Publisher unless verified |

## Tests and reproducible packaging

```sh
cd publishers
python3 -B -m unittest -v test_publisher_core test_deposit
python3 -B build.py --out /tmp/publisher-beta
(cd r1 && python3 -B -m unittest -v test_build)
python3 -B r1/build.py --output /tmp/r1-publishers
```

`tests/test_publishers.py` runs both suites in CI. The deposit tests drive the real client against stand-in servers on a loopback port that follow the published API documents. They cover lost replies, refusals, changed files and tampered drafts. They are not evidence that a live repository accepts a deposit.

Build uses the approved parent owl bytes from the existing brand catalog, checks SHA-256, and produces five separate private-beta ZIPs from one generator and one standard-library validator. The initial three v0.1.0 registrations use the original source commit; v0.1.1 adds the two documented data-deposit providers without changing existing registrations. No runtime dependencies. Author-facing metadata never goes to the provider in this edition. No provider credentials, network endpoints or mutation tool declarations are packaged. Public registry/directory publication requires the existing release gates and actual native QA. Never auto-publish or retry uncertain mutations; do not treat a moderator queue as published.

The existing Research Add-on Factory owns adapters; Study Ledger Development owns optional authorized project references, consent UX and release coordination; hourly QA verifies permissions and source status; support/analytics must distinguish Finder, Publisher and combined routes, exclude QA/owner/bots and retain no content.

For full Publishers, design a shared state contract: local_review -> provider_authorized -> draft_created -> draft_verified -> human_confirmed_exact_deposit -> submitted_once -> provider_status_verified. Unknown mutation outcome is a stop/reconciliation state. Each provider has independent destination/account/role/credentials and capability matrix. User-reviewed packet alone cannot grant write scope. Existing zero-spend requirement, single-writer coordination, privacy, security, cooldowns, localization, responsive design and release gates apply.
