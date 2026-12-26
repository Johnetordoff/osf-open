# Finder for Regeneron Clinical Research

Search trial registrations with Regeneron as the lead sponsor and check an exact NCT number. ClinicalTrials.gov metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-regeneron@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find Regeneron trials on cat allergy. Show the status, dates and link for each.

> Check NCT04981717. Give the official title, phase and conditions.

> Which Regeneron asthma trials are recruiting? Give the NCT number and link of each.

## What it covers

Registrations on ClinicalTrials.gov that name Regeneron Pharmaceuticals as the lead sponsor. Trials where Regeneron is only a collaborator are left out. Regeneron also runs its own [trial site](https://clinicaltrials.regeneron.com/), which this plugin does not search.

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `regeneron_search` | `query` (required), `limit` (1–10, default 5), `page` (1–25, default 1) | Matching records from ClinicalTrials.gov, limited to Regeneron as the lead sponsor |
| `regeneron_record` | `id` (required), `refresh` | One record, checked by its exact ID |

Search example:

```json
{
  "query": "cat allergy",
  "limit": 5
}
```

Lookup example:

```json
{
  "id": "NCT04981717"
}
```

**What you get:** Title, NCT number, sponsor, status, dates and whether results are posted. A lookup adds the phase, conditions, enrollment and a summary.

`omittedCount` and `warnings` report rows that could not be verified. `hasMore: null` means the source gave no total.

## Limits

Trials led by another sponsor are left out. A registration does not show that a treatment works, and nothing here is medical advice. [Source documentation](https://clinicaltrials.gov/data-api/api)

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

Your search words and record IDs go straight to clinicaltrials.gov. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
