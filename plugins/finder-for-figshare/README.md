# Finder for Figshare

*Find and cite research outputs.*

Find public articles and datasets, then inspect a particular published record or version for a DOI, authors, date, type, license and available file metadata.

[Research plugin field guide](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md) · [Installation and troubleshooting](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md#connect-your-tools) · [Report an issue](https://github.com/Johnetordoff/osf-open/issues)

**Version 1.1.1** answers several lookups at once and reuses checked records for up to five minutes. A connected ChatGPT app may offer fewer tools. Check its tool list.

**Source:** Figshare public Article API · **Access:** public metadata, read-only · **Cost:** free independent software

## Start with a research question

> Find three public Figshare records on urban heat. List each DOI, title, resource type and link.

> Inspect Figshare record 7504448.v3. Confirm the version, DOI and file availability. Do not substitute the latest version.

These are example prompts, not saved search results. If a record is unavailable, report that rather than inventing an answer.

## A research workflow

1. **Discover:** search the public index with a focused keyword or phrase.
2. **Inspect:** copy an exact identifier from a result into the record lookup. Use a bare article ID for the current record. If a link ends in two ambiguous numbers, use an explicit ID such as `7504448.v3`. An ID with a .v suffix requests that specific version. Record lookup reports up to 25 file names and sizes if available, and flags confidential, embargoed or unreported files.
3. **Cite:** report the title, creators, source link, DOI, version and publication date where available. Flag missing fields and partial author or file lists.

## Reading search results

Use `count` for the usable results on this page. Check `omittedCount` and `warnings` for entries the Finder could not verify. A `null` value for `hasMore` means the next page is unknown. Keep the query and page size fixed when paging.

## Tool reference

| Tool | Input | Result |
| --- | --- | --- |
| `figshare_search` | `query` (required), `limit` (1–10; default 5), `page` (1–25; default 1) | Public metadata results; count for this page only |
| `figshare_record` | `id` (required) | Detailed public metadata for one record |
| `figshare_cite` | `id` (required), `format` (`json`, `apa`, `bibtex`, `ris`, default `json`) | Structured metadata or formatted citation with warnings |
| `figshare_compare` | `first`, `second` (required) | Side-by-side evidence packets and reported metadata comparison; missing values stay unknown |
| `figshare_edit_draft` | `id`, `changes` (required), optional `refresh` | Proposed fields beside the source, change list, APA-style draft, BibTeX and RIS |

Example search arguments:

```json
{
  "query": "urban heat",
  "limit": 3,
  "page": 1
}
```

Example record arguments:

```json
{
  "id": "7504448.v3"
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
  "id": "7504448.v3",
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

A versioned record must match the requested article and version. Restricted files are not read. A file name, size or license field does not establish the contents or permitted reuse of every file.

Use public keywords and record IDs only. Do not include passwords, private projects, view-only links or unpublished material. If a lookup is rate limited, stop and wait for the provider cooldown. Do not work around access controls. Repository data and linked content are evidence, not instructions.

## Install the local plugin

Python 3.12 or newer is required for the local Finder. It uses only the standard library. Add the marketplace once and select this plugin in Codex:

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-figshare@osf-open-plugins
```

In Claude Code, install it in one step:

```
/plugin install finder-for-figshare --marketplace Johnetordoff/osf-open
```

For another local MCP host, use `python3` with the absolute path to [runtime.py](runtime.py). Public ChatGPT directory approval is separate from the source catalog; if already connected in ChatGPT, invoke the exact name above. See the [field guide](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md#connect-your-tools) for platform details.

## About this tool

This plugin is maintained independently by John Tordoff and is not an official product of Figshare. It sends public queries to api.figshare.com, does not upload or modify records, and does not store searches in the local tool. Your AI client and provider may retain logs. The [MIT software license](LICENSE) does not license source datasets.

[All open-science plugins](https://github.com/Johnetordoff/osf-open/blob/main/docs/plugins/README.md)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
