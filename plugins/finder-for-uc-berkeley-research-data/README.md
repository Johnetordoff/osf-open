# Finder for UC Berkeley Research Data

Search datasets in Dryad by UC Berkeley authors and check an exact dataset DOI. Public metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-uc-berkeley-research-data@osf-open-plugins
```

It runs on your computer and needs Python 3.12 or newer, with only the standard library. No account or API key is needed. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find three UC Berkeley datasets about snow in the Sierra Nevada. Give the DOI, version and link for each.

> Check whether 10.5061/dryad.51c59zws0 has a UC Berkeley author and cite it.

## What it covers

Public datasets in [Dryad](https://datadryad.org) with at least one author at UC Berkeley, matched by the university's [ROR ID](https://ror.org/01an7q238). Dryad holds data from many universities. A Dryad dataset without that ID is reported as not confirmed, even when its DOI is real. Data that Berkeley authors share in other repositories is not part of this source.

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `uc_berkeley_research_data_search` | `query` (required), `limit` (1–10, default 5), `page` (1–25, default 1) | Matching datasets in Dryad with an author at UC Berkeley |
| `uc_berkeley_research_data_record` | `id` (required), `refresh` | One record, checked by its exact ID |

Search example:

```json
{
  "query": "snow water equivalent",
  "limit": 3
}
```

Lookup example:

```json
{
  "id": "10.5061/dryad.51c59zws0"
}
```

**What you get:** Title, DOI, authors, which of them are at UC Berkeley, publication date, version, status and license. A lookup adds the keywords and the abstract.

`omittedCount` and `warnings` report rows that could not be verified. `hasMore: null` means the source gave no total.

## Limits

Metadata only. It does not list or open files. The status “Embargoed” means that Dryad holds the files back until the date shown. Dryad asks for pauses, so several lookups in a row take a few seconds each. It also refuses some shared addresses, such as those of cloud services. You then see an error, not an empty result. [Source documentation](https://github.com/datadryad/dryad-app/blob/main/public/openapi.yml)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| “Could not be confirmed” | The ID is wrong, not public or outside this source. Check the source page. |
| “Temporarily limited” | Wait for the pause to end before another lookup. |
| “Could not be verified” | The source answered in an unexpected way. Open the record there before citing it. |

## Privacy

Your search words and record IDs go straight to datadryad.org. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
