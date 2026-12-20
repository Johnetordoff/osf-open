# Open Scholarship Framework · Publishers

## User-approved product lineup (2026-12-20)

For each supported provider, preserve the existing read-only **Finder for [provider]**, offer a separate authenticated **Publisher for [provider]**, and eventually a combined **Finder & Publisher for [provider]** composed from shared adapters. Independently usable; optional Study Ledger project link. Do not prompt for write authorization during Finder use, install, or metadata preparation. Combined editions do not inherit write visibility or tokens.

The first beta source here prepares a local publication packet for OSF Preprints, OSF Registrations, Zenodo, Harvard Dataverse and Figshare, checks explicitly supplied rights/contributor/destination confirmations, and guides the author to the official submission workflow. It has **no network or write tools**. No claim of authenticated deposit, native end-to-end qualification, automatic Study Ledger linking, or provider acceptance. User review is required; synthetic data only in tests.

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
python3 -B -m unittest -v test_publisher_core
python3 -B build.py --out /tmp/publisher-beta
```

Build uses the approved parent owl bytes from the existing brand catalog, checks SHA-256, and produces five separate private-beta ZIPs from one generator and one standard-library validator. The initial three v0.1.0 registrations use the original source commit; v0.1.1 adds the two documented data-deposit providers without changing existing registrations. No runtime dependencies. Author-facing metadata never goes to the provider in this edition. No provider credentials, network endpoints or mutation tool declarations are packaged. Public registry/directory publication requires the existing release gates and actual native QA. Never auto-publish or retry uncertain mutations; do not treat a moderator queue as published.

The existing Research Add-on Factory owns adapters; Study Ledger Development owns optional authorized project references, consent UX and release coordination; hourly QA verifies permissions and source status; support/analytics must distinguish Finder, Publisher and combined routes, exclude QA/owner/bots and retain no content.

For full Publishers, design a shared state contract: local_review -> provider_authorized -> draft_created -> draft_verified -> human_confirmed_exact_deposit -> submitted_once -> provider_status_verified. Unknown mutation outcome is a stop/reconciliation state. Each provider has independent destination/account/role/credentials and capability matrix. User-reviewed packet alone cannot grant write scope. Existing zero-spend requirement, single-writer coordination, privacy, security, cooldowns, localization, responsive design and release gates apply.
