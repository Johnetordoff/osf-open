# Research workflow coverage

Development candidate: six local Finders 1.1.0 and expanded OSF review skill. Local deterministic run: 140 workflow checks passed across six Finder entry points under Node 24 and Python 3.12; three cache/draft unit tests passed. The revised fixture workflows, including explicit refresh and editing, used 36 upstream fixture requests rather than the prior 56 requests. This measures deterministic request-count reduction, not live latency. This is source-test evidence, not live release qualification.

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

### Editing and performance checks

Each of the six Finder entry points now exercises a local edit preview, preservation of original source metadata, reset, unchanged source after editing, immutable DOI rejection, invalid date rejection, credential-like input rejection, cached record reuse, explicit refresh and cooldown rejection even for cached metadata. The shared cache unit tests exercise expiry, eviction, size caps and failed refresh recovery. The shared draft tests preserve source values and unknown attribution, reject disallowed fields, and bound note lengths. OSF Open's existing review skill adds a local evidence/citation correction workflow; native AI behavior remains unverified.

Local draft edits do **not** alter a remote deposit and do not require credentials. Any authenticated editing must be separately authorized, provider-specific and sandbox-verified with explicit preview/confirmation before write; the source Finders remain read-only.

**Not yet qualified:** live provider data and native AI-client response quality. No synthetic fixtures are production traffic. Keep historical release archives unchanged; complete the [release gate](../../analytics/RELEASE_GATE.md) before shipping candidate versions or updating public directory listings.
