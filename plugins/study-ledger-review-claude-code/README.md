# Study Ledger Review

Compare study outcomes, sample sizes and analysis plans. Check dataset citations and export a single review or a batch.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install study-ledger-review@osf-open-plugins
```

It uses a hosted service for OSF records, with no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first. The report script needs Python 3.10 or newer, with no other packages. To use it in Claude chat or Cowork, allow `api.osf.io`, `zenodo.org`, `api.figshare.com`, `dataverse.harvard.edu`, `api.crossref.org` and `api.datacite.org` under Settings > Capabilities.

## Try it

> Does preprint kqxy8_v1 link to registration h79ws? Cite both and compare their dates.

> Compare the outcomes, sample size and analysis in registration h79ws with preprint kqxy8_v1. Show the wording on both sides.

> Make a report for the studies in cases.json. Which rows should I check by hand?

## Tools

| Tool | What it does |
| --- | --- |
| `osf_search` | Finds public projects, registrations and preprints by words from the title |
| `osf_fetch` | Reads one public record |
| `osf_contributors` | Lists the contributors of a public record |
| `osf_files` | Lists public files, without opening them |
| `osf_compare` | Checks whether a preprint links to a registration, compares the dates and screens the wording |

## Make a report

For a list of studies, or a file to keep, the plugin has a small Python script. Ask for a report, or run the script yourself in the plugin's folder. The included example is invented:

```sh
python3 review/review.py cases.json > review.html
```

Add `--json` for JSON. A file holds a list of 1 to 50 cases. Each case can have:

- `plan` and `report`: a `source`, such as a page, and `primary`, `secondary`, `sample` and `analysis` in the study's own words. For English, one `text` can stand in for those four.
- `registration` and `preprint`: the IDs of a public OSF pair, such as `h79ws` and `kqxy8_v1`. If the preprint does not link to the registration, the case is blocked.
- `finders`: up to five public records to check against the `doi` you expect, such as `zenodo:10916799`.
- `label`: a name for the case.

You can also [review studies in the browser](https://study-ledger-research.pages.dev/review).

## Limits

- It compares wording, not meaning. Check every “different”, “uncertain” or “missing” row in the sources.
- OSF excerpts may be incomplete. Read the full paper and any amendments.
- Dates do not show when data collection began. A match does not prove that the authors followed the plan, and a difference does not prove misconduct.
- It reads public OSF records only. It never signs in to OSF, opens a file or changes a record.
- A report can hold excerpts from your study. Check it before you share it.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | In Claude chat or Cowork, connect the plugin on its Connectors tab. In Claude Code, start a new session. |
| Could not read cases | Use a JSON list of 1 to 50 cases in a file of up to 2 MB. |
| Supply both public IDs | Give the registration and the preprint with its version, such as `kqxy8_v1`, or leave both out. |
| A case is blocked | The preprint does not link to that registration, or one of them was withdrawn. Check that they belong to the same study. |
| A lookup is paused | A source asked to wait. Run the remaining cases later. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

OSF lookups go through the hosted service to OSF. The service counts calls and failures. The report script reads your cases on your computer. It sends only public record IDs, to OSF, Zenodo, Figshare, Harvard Dataverse, Crossref and DataCite. No tracking ID is included. [Usage counts are optional](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/MEASURED_REMOTE.md). Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
