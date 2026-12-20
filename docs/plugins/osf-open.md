<img src="../../assets/icon.png" width="72" alt="">

# OSF Open

*Follow the evidence back to the original research record.*

Search public Open Science Framework projects, registrations and preprints. Inspect available registration answers, contributor credit, dates, identifiers and public OSF Storage file metadata. Where the evidence permits, compare a registration with a preprint or a supplied manuscript.

[Research plugin field guide](README.md) · [Client installation](../../clients/INSTALL.md) · [Report an issue](https://github.com/Johnetordoff/osf-open/issues)

**Source:** public OSF API · **Access:** public metadata, read-only · **Cost:** free independent software

## Start with a research question

> Find public OSF preprints about memory. Give their exact version IDs and links.

> Open https://osf.io/ywsdm/ and list the contributors and public folders. Distinguish bibliographic credit from other contributions.

> Compare the registered outcome with the reported outcome in my supplied manuscript. Cite the registration field and manuscript page, and identify missing evidence.

These are example prompts, not saved search results. Do not infer findings from metadata or incomplete excerpts.

## A research workflow

1. **Discover:** search with public title keywords using `project`, `registration` or `preprint`.
2. **Inspect:** use the exact returned ID or lookup object and keep the matching kind. Preserve the preprint version, source link and dates; disclose truncation or withdrawal.
3. **Trace:** list contributors in their returned order, and inspect public OSF Storage directory metadata. Use a returned folder ID to browse that folder on the same record; follow `next_page` where provided.
4. **Compare:** match the records to the same study first; use explicit links or a user-confirmed pair. Compare registered and reported methods against the evidence on both sides. Label findings consistent, difference for review, or insufficient evidence.

## Build an evidence packet

Ask for a research shortlist or citation audit: one row per confirmed public record, showing title, record kind, source URL, DOI, version, publication or registration date, and any gaps. Identify the exact lookup object before fetching. When comparing records, use the evidence on both sides and report unavailable or truncated fields rather than silently filling them. This is an expanded review workflow using the existing four tools (not a new server endpoint).

## Preview citation or evidence corrections

Prepare a local before/after proposal using the reported source record and separate user-suggested fields. Keep source DOI, identifiers, links, dates, license/access where available and evidence provenance intact. Label every change unverified and reversible. Do not claim that a proposal updates OSF; the public four-tool adapter has no authenticated write tools. For persistent changes use a separately authorized and qualified editor instead.

## Tool reference

| Tool | Required inputs | Result |
| --- | --- | --- |
| `osf_search` | `kind`, `query` | Public title matches and exact lookup objects |
| `osf_fetch` | `kind`, `identifier` | Available public record metadata, registration answers, dates and links |
| `osf_contributors` | `kind`, `identifier` | Public contributor metadata and bibliographic credit |
| `osf_files` | `kind`, `identifier` | Public OSF Storage file and folder metadata |

`osf_search`, `osf_contributors` and `osf_files` support `page` (1–1,000) and `limit` (1–10). `osf_files` also accepts a returned `folder_id`.

Example search arguments:

```json
{
  "kind": "preprint",
  "query": "memory",
  "limit": 3
}
```

Example file-list arguments:

```json
{
  "kind": "project",
  "identifier": "ywsdm",
  "limit": 3
}
```

## What the record can—and cannot—tell you

File listings do not read file contents. Record links or similar titles do not establish that a study followed its plan. Abstracts alone cannot prove methods, analyses or outcomes. Distinguish registration metadata from manuscript evidence, cite both sides of a comparison, and do not infer misconduct. See the [study review workflow](../../skills/review-study/SKILL.md).

Keep private material, manuscript text, tokens and view-only links out of tool inputs. If a provider limits requests, stop and wait for the cooldown. Never route around access controls.

## Connect OSF Open

If already connected in ChatGPT or ChatGPT Live, ask for OSF Open by name in a new chat. The [source marketplace](../../clients/INSTALL.md#github-marketplace-for-chatgpt-workspaces-and-codex) is a different distribution route and does not import a private hosted deployment.

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add osf-open@osf-open-plugins
```

For a local MCP server, see the [installation guide](../../clients/INSTALL.md#claude-desktop-and-other-local-mcp-clients).

## About this tool

Independent free software by John Tordoff. The public adapter does not upload, modify or delete records or read private data. Hosts and OSF may log activity. The [MIT software license](../../LICENSE) does not license source records.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
