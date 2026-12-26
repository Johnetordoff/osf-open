# Finder for R1 Universities

Find DataCite records linked to the 187 universities on the 2025 R1 roster by a creator or contributor affiliation. Verify citations and prepare research translations.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-r1-universities@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Compare climate datasets linked to MIT and Stanford, and check the first DOI.

> Which R1 universities have “Texas” in their name? Then search two of them for water research.

> Find research on coral reefs across all R1 universities. Show the affiliation evidence for each result.

## Tools

| Tool | What it does |
| --- | --- |
| `r1_campuses` | Finds a university by name, abbreviation or ROR ID, and gives its three-digit key |
| `r1_search` | Searches a public topic across all 187 universities or the ones you name |
| `r1_record` | Checks one record by its exact ID and can prepare it for translation |

## Limits

- A match shows that DataCite links an author or contributor to the university. It does not show that the work is in the university's own repository, is peer reviewed or is free to read.
- Many records name no university ID, so a short list does not mean that there is little research.
- For one university, its own plugin in the [campus list](https://github.com/Johnetordoff/osf-open/tree/main/plugins/r1-campuses) adds fewer choices to a session.
- The universities do not run or endorse this plugin.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | In Claude chat or Cowork, connect the plugin on its Connectors tab. In Claude Code, start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go to the [hosted service](https://r1-research-finder.johnetordoff.chatgpt.site/) and to DataCite. The service may count calls and failures. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
