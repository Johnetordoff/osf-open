# Finder for University of Nairobi Research Archive

Search public research records in the University of Nairobi Research Archive through the OpenAlex index and check an exact record. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-nairobi-research-archive@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Use Finder for University of Nairobi Research Archive to search for “agriculture”. Check the first result and cite it.

> Find “Control of water pollution from agriculture” in University of Nairobi Research Archive and cite it.

> Find three University of Nairobi Research Archive records about “agriculture”, with their authors, dates and links.

## Tools

| Tool | What it does |
| --- | --- |
| `nairobi_research_archive_search` | Searches by public keywords |
| `nairobi_research_archive_record` | Checks one record by its exact ID |

## Limits

A search returns up to three records that OpenAlex lists for this repository. OpenAlex can miss records and limits how many anonymous requests you can make each day. Metadata does not establish that files are open to download.

The institution behind this source does not run or endorse the plugin.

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

Your search words and record IDs go straight to OpenAlex (`api.openalex.org`). Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
