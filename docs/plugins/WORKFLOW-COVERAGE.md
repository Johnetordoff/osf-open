# Research workflow coverage

Version 1.1.1 includes six local Finders and the expanded OSF review skill. On Python 3.12, all 164 workflow checks and 39 Python unit and regression tests (28 for the shared core, 11 for Zenodo) passed. The expanded suite made 36 simulated requests, the same number as the earlier 140-check suite. These figures measure request counts in fixtures only. Live provider and native client qualification remain open.

| Plugin | Core documented paths | Added research path | Offline verification |
| --- | --- | --- | --- |
| Harvard Dataverse | Keyword search, exact DOI, latest published version, license and file restriction metadata | APA-style, BibTeX and RIS citations, local draft edits and two-record comparisons | Actual local server with synthetic provider responses |
| Figshare | Public search, version-pinned record, license, available file metadata | APA-style, BibTeX and RIS citations, local draft edits and two-record comparisons | Actual local server; pinned versions and embargoed manifest fixture |
| Dryad | Dataset search, DOI lookup, authors, publication date, status, version and keywords | APA-style, BibTeX and RIS citations, local draft edits and two-record comparisons | Actual local server; public dataset fixtures |
| PANGAEA | DataCite title phrase, exact DOI, indexed metadata | APA-style, BibTeX and RIS citations, local draft edits and two-record comparisons | Actual local server; DataCite client and title-phrase validation |
| Mendeley Data | DataCite keyword search, version DOI and available citation fields | APA-style, BibTeX and RIS citations, local draft edits and two-record comparisons | Actual local server; DataCite client and version suffix |
| Zenodo | Search, inspect specific release, compare versions/checksums, APA/BibTeX/RIS export | Compact evidence brief with concept/release DOI, warnings, and reported access | Actual local server; synthetic releases and reported checksum changes |
| OSF Open | Search, fetch, public contributor credit and file metadata; compare study evidence using the review workflow | Research evidence packet and citation audit using existing four tools | Existing Python and Worker regression suites; agent workflow documented, native persona response still unverified |

Run `python3 -B scripts/check_finders.py` for catalog/package inventory and `python3 -B scripts/check_finder_workflows.py` for all six Finder workflow fixtures. Both execute the actual local stdio entry points with network replaced by deterministic responses. The latter also asserts rejection of private URLs, unexpected methods and invalid paging/arguments, that an invalid second identifier causes no upstream request, and that a provider 429 prevents follow-up calls. The OSF-specific tests run in `scripts/check_offline.sh`.

### Maintaining the six local Finders

All six Finders run on the Python standard library. Five share [scripts/finders/finder_core.py](../../scripts/finders/finder_core.py): the stdio transport, input checks, response reader, evidence helpers, repository tools, request pacing and, for PANGAEA and Mendeley Data, the DataCite adapter. Each plugin's `runtime.py` owns its provider settings and any specialized logic. Zenodo keeps its own self-contained `runtime.py` for its version handling, redirects and citation exports.

Run `python3 -B scripts/sync_finders.py` after a shared change and commit the updated copies with their source. Each marketplace installation receives just its own folder. It needs no build step, sibling plugins or extra dependencies. The offline checks reject stale copies and start each Finder from an isolated temporary directory. The JavaScript modules beside `finder_core.py` still serve the R1 university build until it moves to Python.

```sh
python3 -B scripts/check_finders.py
python3 -B scripts/check_finder_workflows.py
python3 -B -m unittest client_tests.test_finder_core client_tests.test_zenodo_runtime
python3 -B -m unittest discover -s client_tests -p test_finder_cross_platform.py
```

### Search and import checks

Each second-page fixture contains an unusable row and a different verified record. Tests check the new ID, omission count and warning. Further cases cover wrong DataCite accounts and DOIs, an ambiguous Figshare URL, an empty PANGAEA phrase, restricted Zenodo files and changes in creator order. Citation tests check source identifiers, draft labels, omitted notes, missing attribution and escaping for import.

The isolated install check verifies every Finder tool appears in its own guide and runs all 18 JSON examples from the six READMEs against fixture responses. The cross-platform test launches seven local manifests and checks 35 read-only names and function schemas, including four OSF Open tools. These checks run locally without a hosted AI client.

### Editing and performance checks

Each of the six Finder entry points now exercises a local edit preview, preservation of original source metadata, reset, unchanged source after editing, immutable DOI rejection, invalid date rejection, credential-like input rejection, cached record reuse, explicit refresh and cooldown rejection even for cached metadata. The shared cache unit tests exercise expiry, eviction, size caps and failed refresh recovery. The shared draft tests preserve source values and unknown attribution, reject disallowed fields, and bound note lengths. OSF Open's existing review skill adds a local evidence/citation correction workflow; native AI behavior remains unverified.

Local draft edits do **not** alter a remote deposit and do not require credentials. Any authenticated editing must be separately authorized, provider-specific and sandbox-verified with explicit preview/confirmation before write; the source Finders remain read-only.

**Not yet qualified:** live provider data and native AI-client response quality. No synthetic fixtures are production traffic. Keep historical release archives unchanged; complete the [release gate](../../analytics/RELEASE_GATE.md) before shipping candidate versions or updating public directory listings.
