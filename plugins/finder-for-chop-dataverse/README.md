# Finder for CHOP Dataverse

Search the Children's Hospital of Philadelphia collection in Harvard Dataverse and check an exact dataset DOI. Public metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-chop-dataverse@osf-open-plugins
```

It runs on your computer and needs Python 3.12 or newer, with only the standard library. No account or API key is needed. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find three CHOP datasets about child growth. Give the DOI, version and link for each.

> Check whether 10.7910/DVN/K2L0TN is in the CHOP collection and cite it.

## What it covers

Published datasets in the [CHOP collection](https://dataverse.harvard.edu/dataverse/chop) of Harvard Dataverse, including its sub-collections. A dataset elsewhere in Harvard Dataverse is reported as not confirmed, even when its DOI is real.

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `chop_dataverse_search` | `query` (required), `limit` (1–10, default 5), `page` (1–25, default 1) | Matching records from the CHOP collection in Harvard Dataverse |
| `chop_dataverse_record` | `id` (required), `refresh` | One record, checked by its exact ID |

Search example:

```json
{
  "query": "growth",
  "limit": 3
}
```

Lookup example:

```json
{
  "id": "10.7910/DVN/K2L0TN"
}
```

**What you get:** Title, DOI, authors, publication date, version and file count. A lookup adds the collection, subjects and a description.

`omittedCount` and `warnings` report rows that could not be verified. `hasMore: null` means the source gave no total.

## Limits

Metadata only. It does not list files, licenses or access restrictions, so check those on the dataset page. [Source documentation](https://guides.dataverse.org/en/latest/api/search.html)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| “Could not be confirmed” | The ID is wrong, not public or outside this source. Check the source page. |
| “Temporarily limited” | Wait for the pause to end before another lookup. |
| “Could not be verified” | The source answered in an unexpected way. Open the record there before citing it. |

## Privacy

Your search words and record IDs go straight to dataverse.harvard.edu. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
