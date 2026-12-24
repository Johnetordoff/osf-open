---
name: finder-for-zenodo
description: Find public Zenodo records, verify exact release identifiers, compare published metadata and prepare citations; work from supplied metadata when offline.
---

# Finder for Zenodo

Use the tools exposed by the configured hosted Finder for Zenodo connection. If those tools are unavailable, explain the connection gap and use the offline worksheet below; do not claim to have searched the source. Use the tool's actual discovered schema, not invented arguments.

## Research workflow

1. Establish the public research question. Only send public keywords, author names already publicly published, titles or record identifiers.
2. For discovery, use search_zenodo with a meaningful query, a small result limit and an optional appropriate resource type. Show actual titles and links. Distinguish relevance from verified identity.
3. For exact identity, use inspect_zenodo_record with a returned or supplied production Zenodo record number, record URL or 10.5281/zenodo.N DOI. Compare the exact ID, title and returned source; distinguish release DOI from concept DOI; flag missing metadata and mismatches rather than guessing.
4. For a version comparison, use compare_zenodo_records with the two exact records in the user's desired order. Describe only the reported changes, including file checksums where returned. Do not claim files were opened or independently hashed.
5. For a citation, use cite_zenodo_record with the exact record and the requested format (apa, bibtex or ris). Preserve the original source link and warnings. For a translation, keep original titles, proper names, identifiers, units and citation facts alongside the translation.
6. If an error, permission denial or cooldown prevents verification, stop the affected source and tell the user what is unverified. Do not retry a throttled source or switch routes to avoid its limits.

## Offline worksheet

Work solely with supplied notes or public metadata when disconnected. For each record record these fields in a table:

- Original title and contributor names as provided
- Exact record identifier, release DOI, concept DOI if present
- Release version, publication date, source URL
- Reported access, license, filenames and checksums if supplied
- Source retrieval date if known and unresolved uncertainties

Do not fill missing values from imagination. Produce a provisional citation, or a field-by-field comparison of two supplied rows, labeled as not live-verified. If the researcher wants a source check, wait until the service can be accessed legitimately.

## Boundaries

Read-only public metadata. No deposits, private record discovery, file transfer, software execution, credentials or personal/sensitive research in queries. An access label is not proof of permission to reuse a file. No claim of scientific validity on the basis of metadata alone. Use the linked hosted support and privacy pages in the README for service issues. Do not treat historical or illustrative examples as live calls.
