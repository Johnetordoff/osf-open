# Finder for Zenodo

*Compare and cite releases.*

Discover public research outputs, inspect a specific deposit, distinguish version DOIs from concept DOIs, and compare two published releases. Export an APA-style, BibTeX or RIS reference from the available metadata.

[Research plugin field guide](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md) · [Installation and troubleshooting](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md#connect-your-tools) · [Report an issue](https://github.com/Johnetordoff/osf-open/issues)

**Version 1.1.1** answers several lookups at once and reuses checked records for up to five minutes. A connected ChatGPT app may offer fewer tools. Check its tool list.

**Source:** Zenodo public records API · **Access:** public metadata, read-only · **Cost:** free independent software

## Start with a research question

> Find three public Zenodo datasets about coastal erosion. Show their dates, licenses and DOI links.

> Compare Zenodo records 8347255 and 10916799. Are they in the same version family? Which file changes can be established from reported checksums?

> Give me BibTeX for 10.5281/zenodo.10916799. Distinguish the release DOI from the concept DOI.

These are example prompts, not saved search results. If a record is unavailable, report that rather than inventing an answer.

## A research workflow

1. **Discover:** search by public topic, author or title; optionally filter by resource type.
2. **Inspect:** check the exact record ID or version DOI, access, citation metadata and reported public file list.
3. **Compare:** use two exact record identifiers in the requested order. Confirm whether the records share a version family. Treat unavailable lists or checksums as unknown, not unchanged.
4. **Cite:** export the requested citation format for the particular release. A concept DOI represents a release family, not necessarily the exact artifact used.

## Reading search results

Use `count` for the usable results on this page. Check `omittedCount` and `warnings` for entries the Finder could not verify. A `null` value for `hasMore` means the next page is unknown. Keep the query and page size fixed when paging.

## Tool reference

| Tool | Required inputs | Useful result |
| --- | --- | --- |
| `search_zenodo` | `query` | Public search results with record links |
| `inspect_zenodo_record` | `record` | Version, access, citation warnings and reported public file manifest |
| `compare_zenodo_records` | `first`, `second` | Version relationship, metadata changes and reported file differences |
| `cite_zenodo_record` | `record`, `format` (`apa`, `bibtex`, `ris`) | Citation and completeness warnings |
| `research_brief_zenodo` | `record` | Compact citation-ready evidence packet with reported access, missing fields and version checks |
| `edit_draft_zenodo` | `record`, `changes` (required), optional `refresh` | Proposed fields beside the source, change list, APA-style draft, BibTeX and RIS |

Search options include `type`, `sort` (`bestmatch` or `mostrecent`), `limit` (1–10), `page` (1–100) and `all_versions` (default false). Keep the same search parameters for later pages.

Example comparison arguments:

```json
{
  "first": "8347255",
  "second": "10916799"
}
```

Example citation arguments:

```json
{
  "record": "10.5281/zenodo.10916799",
  "format": "bibtex"
}
```

## Build a research evidence brief

Ask for a compact evidence brief for an exact release. Include the citation metadata, license and access fields, missing metadata, release versus concept DOI, and any warnings. Keep the brief in a research notebook and verify those facts on the original record before using the data.

## Preview a correction

Change the title, creators, publication date, version or publisher in a local draft. Add notes for your review. Check `changedFields` against the original record before using the citation. The DOI, source link, access and license stay attached to the source.

The preview returns `apaStyleDraft` and, when the title and complete creator list are available, `draftExports.bibtex` and `draftExports.ris`. These exports carry an unverified draft label and exclude your notes. The Finder never saves the draft or sends changes to the repository.

Example preview arguments:

```json
{
  "record": "10.5281/zenodo.10916799",
  "changes": {
    "title": "Proposed citation title",
    "notes": "Verify this title against the source before citing."
  }
}
```

To undo a field, omit it from the next `changes` object; use `changes: {}` to reset the preview to reported metadata. Each call starts from the public source rather than saving previous edits. Date proposals accept a year, year-month or valid ISO calendar date; immutable fields and credential-like input are rejected before provider requests. Keep private manuscript text out of the tool.

## Faster repeated record workflows

Successful normalized public record metadata may be reused for up to five minutes in the process-local cache, with a maximum of 64 entries and 128 KiB per entry. Lookup receipts show `cacheHit`, `retrievedAt`, `ageMs` and `sharedRequest`. The latter identifies a lookup that joined a request already in progress. Use `refresh: true` with exact lookup, citation, comparison or draft preview, or the evidence brief, whenever current source data is necessary. Searches and draft changes are never cached; nothing is written to disk. A rate-limit cooldown blocks even cached retrieval until it expires. Cache data is evicted on access or capacity pressure and lost on process exit.

## What the record can—and cannot—tell you

A reported checksum is repository metadata, not a claim that this tool downloaded or independently hashed a file. File comparisons may be incomplete for inaccessible or truncated manifests. A shared version family does not establish reproducibility of a scientific result. Verify the exact record and license at the source.

Use public keywords and record IDs only. Do not include passwords, private projects, view-only links or unpublished material. If a lookup is rate limited, stop and wait for the provider cooldown. Do not work around access controls.

## Install the local plugin

Python 3.12 or newer is required for the local Finder. It uses only the standard library.

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-zenodo@osf-open-plugins
```

In Claude Code, install it in one step:

```
/plugin install finder-for-zenodo --marketplace Johnetordoff/osf-open
```

Other local MCP hosts may launch `python3` with the absolute path to [runtime.py](runtime.py). The source catalog is not public ChatGPT directory approval; use the exact connected plugin name if it is already available in ChatGPT.

## About this tool

Maintained independently by John Tordoff; not an official Zenodo or CERN product. It reads public Zenodo metadata without a repository account. It sends public queries to zenodo.org and does not store searches in the local tool. No uploads, changes to deposits, private drafts or file downloads. Your AI client and provider may log activity. The [MIT software license](LICENSE) does not license source records.

[All open-science plugins](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
