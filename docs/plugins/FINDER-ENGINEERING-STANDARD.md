# Finder engineering standard (proposed)

[Open Scholarship Framework](https://openscholarshipframework.org/) · [Plugin field guide](README.md) · [Release gate](../../analytics/RELEASE_GATE.md)

Preserve existing plugin identities, tool names, schemas and release history. Prefer additive capabilities and shared, dependency-free helpers. Existing runtime and evidence modules take precedence over new abstractions. Do not weaken access controls or existing release gates.

## Code contract

Separate input validation, provider transport, normalization, evidence and presentation. Treat upstream content as untrusted. Bound response bytes, pagination, time and concurrency. Use allowlisted HTTPS origins, validate redirects and reject credentials and private URLs. Never log sensitive queries. Respect Retry-After and stop on access challenges. Distinguish unsupported, blocked, cooldown, failed and untested.

Return compact metadata by default; fetch details on demand. Preserve canonical identifiers, source URLs, version, attribution and missing-field uncertainty. Distinguish provider-reported checksums from independently computed checksums. Never infer an exact revision from an unversioned identifier.

## Documentation contract

Each existing Finder README should link to the Framework and the provider's official documentation, explain independence, scope, authentication, rate limits, supported operations, examples, output fields, limitations, privacy, licensing, installation, offline tests, live evidence and support. Public marketplace descriptions should be at least 500 words where platform limits permit; do not inflate capability claims. Maintain English, Arabic, Chinese, French, Russian and Spanish localization with original identifiers unchanged.

## Priority upgrades

| Finder | Offline implementation and fixture coverage |
| --- | --- |
| Zenodo | Bounded streaming checksum calculation; mismatch, unknown algorithm and oversize cases |
| Harvard Dataverse | Variable metadata and codebook normalization; missing fields |
| Dryad | Bounded CSV inspection; quoted fields, missing values, unsupported formats |
| Figshare | Version and file comparisons; incomplete manifests |
| UCLA Dataverse | Direct API adapter; identity and collection validation |
| PANGAEA | Geographic and scientific filters; invalid coordinates and antimeridian |
| arXiv | Exact revision parsing; version mismatch |
| PubMed Central | Eligible JATS sections and tables; license and access restrictions |
| bioRxiv | Version and publication matching; ambiguous relationships |

File retrieval requires an explicitly eligible public file, validated source, bounded streaming, no execution and no persistence by default. Keep the existing metadata-only behavior until the relevant feature passes release review.

## Qualification workflow

1. Read component instructions and existing tests; preserve current runtime and evidence helpers.
2. Implement pure functions and synthetic fixtures without network or credentials.
3. Run Node built-in tests and existing repository suites on documented runtime versions. Record exact commit, commands and outcomes.
4. Check package entry points and backward compatibility. Separate offline, live provider, native agent and production evidence.
5. Live tests use public examples and provider cooldowns; no repeated failed calls or paid services.
6. Apply existing release gates and update the existing plugin only. Do not create duplicates or describe unverified capabilities as published.
