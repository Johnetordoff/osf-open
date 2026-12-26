# Finder for Memorial Sloan Kettering cBioPortal

Search public cancer genomics studies on the cBioPortal site that Memorial Sloan Kettering hosts, and check an exact study ID. Study metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-msk-cbioportal@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find lung cancer studies in cBioPortal. Show the sample count and publication for each.

> Check the study asclc_msk_2024. Who ran it, and how many samples does it have?

> Which cBioPortal studies cover breast cancer? List the study IDs and their publications.

## What it covers

Study descriptions on the public [cBioPortal](https://www.cbioportal.org/). Memorial Sloan Kettering hosts the site, but many studies come from other institutions.

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `msk_cbioportal_search` | `query` (required), `limit` (1–10, default 5), `page` (1–25, default 1) | Matching records from the public cBioPortal study catalog |
| `msk_cbioportal_record` | `id` (required), `refresh` | One record, checked by its exact ID |

Search example:

```json
{
  "query": "lung",
  "limit": 5
}
```

Lookup example:

```json
{
  "id": "asclc_msk_2024"
}
```

**What you get:** Title, study ID, cancer type, sample count, publication and PubMed ID. A lookup adds the reference genome, import date and description.

`omittedCount` and `warnings` report rows that could not be verified. `hasMore: null` means the source gave no total.

## Limits

Study descriptions only. It does not return patient, sample or mutation data, and it cannot give a total count. [Source documentation](https://www.cbioportal.org/api/swagger-ui/index.html)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |
| A result could not be verified | The source answered in an unexpected way. Open the record there before you cite it. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go straight to www.cbioportal.org. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
