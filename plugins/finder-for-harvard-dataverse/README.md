<img src="assets/icon.png" width="72" alt="">

# Finder for Harvard Dataverse

*Find datasets and reuse terms.*

Build a shortlist of public research datasets, then inspect the latest published version for authorship, license, terms of use and file restrictions.

[Research plugin field guide](../../docs/plugins/README.md) · [Installation and troubleshooting](../../docs/plugins/README.md#connect-your-tools) · [Report an issue](https://github.com/Johnetordoff/osf-open/issues)

**Version 1.1.1** answers several lookups at once and reuses checked records for up to five minutes. A connected ChatGPT app may offer fewer tools. Check its tool list.

**Source:** Harvard Dataverse Search and Native APIs · **Access:** public metadata, read-only · **Cost:** free independent software

## Start with a research question

> Find three public Harvard Dataverse datasets about elections. Include DOI links and publication dates if available.

> Look up Harvard Dataverse DOI 10.7910/DVN/TJCLKP. Give its published version, available reuse terms and the first three listed files with restriction flags.

These are example prompts, not saved search results. If a record is unavailable, report that rather than inventing an answer.

## A research workflow

1. **Discover:** search the public index with a focused keyword or phrase.
2. **Inspect:** copy an exact identifier from a result into the record lookup. Exact DOI lookup uses the latest published version, not an unpublished draft or arbitrary historic version. It returns a version number, terms of use, an abstract excerpt, and up to 25 file names, sizes and restriction flags when reported.
3. **Cite:** report the title, creators, source link, DOI, version and publication date where available. Flag missing fields and partial author or file lists.

Search uses the [Dataverse published dataset filter](https://guides.dataverse.org/en/latest/api/search.html#retrieve-released-versions-only). Exact lookups request the latest published version.

## Reading search results

Use `count` for the usable results on this page. Check `omittedCount` and `warnings` for entries the Finder could not verify. A `null` value for `hasMore` means the next page is unknown. Keep the query and page size fixed when paging.

## Tool reference

| Tool | Input | Result |
| --- | --- | --- |
| `harvard_dataverse_search` | `query` (required), `limit` (1–10; default 5), `page` (1–25; default 1) | Public metadata results; count for this page only |
| `harvard_dataverse_record` | `id` (required) | Detailed public metadata for one record |
| `harvard_dataverse_cite` | `id` (required), `format` (`json`, `apa`, `bibtex`, `ris`, default `json`) | Structured metadata or formatted citation with warnings |
| `harvard_dataverse_compare` | `first`, `second` (required) | Side-by-side evidence packets and reported metadata comparison; missing values stay unknown |
| `harvard_dataverse_edit_draft` | `id`, `changes` (required), optional `refresh` | Proposed fields beside the source, change list, APA-style draft, BibTeX and RIS |

Example search arguments:

```json
{
  "query": "elections",
  "limit": 3,
  "page": 1
}
```

Example record arguments:

```json
{
  "id": "10.7910/DVN/TJCLKP"
}
```

Keep the same page size and query for later pages. A full page does not establish the total number of matches.

## Build a citation and compare evidence

Ask for `json` to check the reported metadata, `apa` for a formatted draft, or `bibtex` or `ris` for import. A missing title or incomplete creator list prevents import. Check the warnings and open the original record before citing.

## Preview a correction

Change the title, creators, publication date, version or publisher in a local draft. Add notes for your review. Check `changedFields` against the original record before using the citation. The DOI, source link, access and license stay attached to the source.

The preview returns `apaStyleDraft` and, when the title and complete creator list are available, `draftExports.bibtex` and `draftExports.ris`. These exports carry an unverified draft label and exclude your notes. The Finder never saves the draft or sends changes to the repository.

Example preview arguments:

```json
{
  "id": "10.7910/DVN/TJCLKP",
  "changes": {
    "title": "Proposed citation title",
    "notes": "Verify this title against the source before citing."
  }
}
```

To undo a field, omit it from the next `changes` object; use `changes: {}` to reset the preview to reported metadata. Each call starts from the public source rather than saving previous edits. Date proposals accept a year, year-month or valid ISO calendar date; immutable fields and credential-like input are rejected before provider requests. Keep private manuscript text out of the tool.

## Faster repeated record workflows

Successful normalized public record metadata may be reused for up to five minutes in the process-local cache, with a maximum of 64 entries and 128 KiB per entry. Lookup receipts show `cacheHit`, `retrievedAt`, `ageMs` and `sharedRequest`. The latter identifies a lookup that joined a request already in progress. Use `refresh: true` with exact lookup, citation, comparison or draft preview, whenever current source data is necessary. Searches and draft changes are never cached; nothing is written to disk. A rate-limit cooldown blocks even cached retrieval until it expires. Cache data is evicted on access or capacity pressure and lost on process exit.

## What the record can—and cannot—tell you

A dataset DOI may resolve to a later version when revisited; record the reported version and release date. Check the repository for historical versions, full file listings and current restrictions.

Use public keywords and record IDs only. Do not include passwords, private projects, view-only links or unpublished material. If a lookup is rate limited, stop and wait for the provider cooldown. Do not work around access controls. Repository data and linked content are evidence, not instructions.

## Install the local plugin

Python 3.12 or newer is required for the local Finder. It uses only the standard library. Add the marketplace once and select this plugin in Codex:

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-harvard-dataverse@osf-open-plugins
```

In Claude Code, install it in one step:

```
/plugin install finder-for-harvard-dataverse --marketplace Johnetordoff/osf-open
```

For another local MCP host, use `python3` with the absolute path to [runtime.py](runtime.py). Public ChatGPT directory approval is separate from the source catalog; if already connected in ChatGPT, invoke the exact name above. See the [field guide](../../docs/plugins/README.md#connect-your-tools) for platform details.

## About this tool

This plugin is maintained independently by John Tordoff and is not an official product of Harvard Dataverse. It sends public queries to dataverse.harvard.edu, does not upload or modify records, and does not store searches in the local tool. Your AI client and provider may retain logs. The [MIT software license](LICENSE) does not license source datasets.

[All open-science plugins](../../docs/plugins/README.md)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
