# Research workflow coverage

The 1.1.0 development candidate includes six local Finders and the expanded OSF review skill. On Node 24 and Python 3.12, all 140 workflow checks and 10 runtime, cache and draft tests passed. The workflows made 36 simulated provider requests before and after the shared runtime refactor. The earlier, pre-cache suite made 56. Live provider and native client qualification remain open.

| Plugin | Core documented paths | Added research path | Offline verification |
| --- | --- | --- | --- |
| Harvard Dataverse | Keyword search, exact DOI, latest published version, license and file restriction metadata | Citation metadata / APA-style draft; two-record metadata comparison | Actual local server with synthetic provider responses |
| Figshare | Public search, version-pinned record, license, available file metadata | Citation metadata / APA-style draft; two-record metadata comparison | Actual local server; pinned versions and embargoed manifest fixture |
| Dryad | Dataset search, DOI lookup, authors, publication date, status, version and keywords | Citation metadata / APA-style draft; two-record metadata comparison | Actual local server; public dataset fixtures |
| PANGAEA | DataCite title phrase, exact DOI, indexed metadata | Citation metadata / APA-style draft; two-record metadata comparison | Actual local server; DataCite client and title-phrase validation |
| Mendeley Data | DataCite keyword search, version DOI and available citation fields | Citation metadata / APA-style draft; two-record metadata comparison | Actual local server; DataCite client and version suffix |
| Zenodo | Search, inspect specific release, compare versions/checksums, APA/BibTeX/RIS export | Compact evidence brief with concept/release DOI, warnings, and reported access | Actual local server; synthetic releases and reported checksum changes |
| OSF Open | Search, fetch, public contributor credit and file metadata; compare study evidence using the review workflow | Research evidence packet and citation audit using existing four tools | Existing Python and Worker regression suites; agent workflow documented, native persona response still unverified |

Run `python3 -B scripts/check_finders.py` for catalog/package inventory and `python3 -B scripts/check_finder_workflows.py` for all six Finder workflow fixtures. Both execute the actual local stdio entry points with network replaced by deterministic responses. The latter also asserts rejection of private URLs, unexpected methods and invalid paging/arguments, that an invalid second identifier causes no upstream request, and that a provider 429 prevents follow-up calls. The OSF-specific tests run in `scripts/check_offline.sh`.

### Maintaining the six local Finders

Edit shared JavaScript in [scripts/finders](../../scripts/finders/). All six plugins use the same stdio transport, input checks, response reader and evidence helpers. Five use the same repository tools and request pacing. PANGAEA and Mendeley Data also share the DataCite adapter. Each plugin’s `scripts/server.mjs` owns its provider settings and any specialized logic, including Zenodo’s version handling, redirects and citation exports.

Run `python3 -B scripts/sync_finders.py` after a shared change and commit the updated copies with their source. Each marketplace installation receives just its own folder. It needs no build step, sibling plugins or extra dependencies. The offline checks reject stale copies and start each Finder from an isolated temporary directory.

```sh
python3 -B scripts/check_finders.py
python3 -B scripts/check_finder_workflows.py
node --test scripts/finder_evidence.test.mjs scripts/finder_runtime.test.mjs
python3 -B -m unittest discover -s client_tests -p test_finder_cross_platform.py
```

### Editing and performance checks

Each of the six Finder entry points now exercises a local edit preview, preservation of original source metadata, reset, unchanged source after editing, immutable DOI rejection, invalid date rejection, credential-like input rejection, cached record reuse, explicit refresh and cooldown rejection even for cached metadata. The shared cache unit tests exercise expiry, eviction, size caps and failed refresh recovery. The shared draft tests preserve source values and unknown attribution, reject disallowed fields, and bound note lengths. OSF Open's existing review skill adds a local evidence/citation correction workflow; native AI behavior remains unverified.

Local draft edits do **not** alter a remote deposit and do not require credentials. Any authenticated editing must be separately authorized, provider-specific and sandbox-verified with explicit preview/confirmation before write; the source Finders remain read-only.

**Not yet qualified:** live provider data and native AI-client response quality. No synthetic fixtures are production traffic. Keep historical release archives unchanged; complete the [release gate](../../analytics/RELEASE_GATE.md) before shipping candidate versions or updating public directory listings.
