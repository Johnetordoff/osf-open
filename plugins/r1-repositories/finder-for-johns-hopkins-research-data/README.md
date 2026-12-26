# Finder for Johns Hopkins Research Data Repository

Search Johns Hopkins Research Data Repository at Johns Hopkins University via DataCite. Check public citation metadata against that repository.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-johns-hopkins-research-data@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Find one record about “robot” in Johns Hopkins Research Data Repository. Check its ID and cite the source.

> Check 10.7281/t1/ep0w7y in Johns Hopkins Research Data Repository and cite it.

> Find three Johns Hopkins Research Data Repository records about “robot”, with their authors, dates and links.

## Tools

| Tool | What it does |
| --- | --- |
| `johns_hopkins_research_data_search` | Searches by public keywords. Returns up to three records |
| `johns_hopkins_research_data_record` | Checks one record by the exact ID that a search returned |

## Limits

Results come from the DataCite index of this repository, which can miss records. A record does not show that its files are open to download. If authors, dates or a license are missing, check the original page.

The university does not run or endorse this plugin.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go to DataCite, which may log them. The plugin saves nothing. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
