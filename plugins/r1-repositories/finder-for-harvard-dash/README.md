# Finder for Digital Access to Scholarship at Harvard (DASH)

Search Digital Access to Scholarship at Harvard (DASH) at Harvard University via OpenAlex. Check public citation metadata against that repository.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-harvard-dash@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Find one record about “health” in Digital Access to Scholarship at Harvard (DASH). Check its ID and cite the source.

> Find “The impact of funding for federally qualified health centers on utilization and emergency department visits in Massachusetts” in Digital Access to Scholarship at Harvard (DASH) and cite it.

> Find three Digital Access to Scholarship at Harvard (DASH) records about “health”, with their authors, dates and links.

## Tools

| Tool | What it does |
| --- | --- |
| `harvard_dash_search` | Searches by public keywords. Returns up to three records |
| `harvard_dash_record` | Checks one record by the exact ID that a search returned |

## Limits

Results come from the OpenAlex index of this repository, which can miss records. OpenAlex limits how many anonymous requests you can make each day. A record does not show that its files are open to download. If authors, dates or a license are missing, check the original page.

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

Your search words and record IDs go to OpenAlex, which may log them. The plugin saves nothing. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
