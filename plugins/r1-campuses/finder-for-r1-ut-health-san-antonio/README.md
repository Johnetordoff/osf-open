# Finder for The University of Texas Health Science Center at San Antonio

Find DataCite records linked to The University of Texas Health Science Center at San Antonio by a creator or contributor affiliation. Verify citations and prepare research translations.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-r1-ut-health-san-antonio@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Find The University of Texas Health Science Center at San Antonio research on “Elafibranor biochemical cholangitis”. Show the affiliation evidence for each result.

> Check DOI 10.6084/m9.figshare.c.8920466.v1 and cite it if it lists The University of Texas Health Science Center at San Antonio.

> Find a dataset by The University of Texas Health Science Center at San Antonio authors and translate its title into Spanish. Keep the original beside it.

## Tools

| Tool | What it does |
| --- | --- |
| `r1_search` | Searches public records that list The University of Texas Health Science Center at San Antonio as an author's or contributor's affiliation |
| `r1_record` | Checks one record by its exact ID and can prepare it for translation |
| `r1_campuses` | Shows the university and the ROR ID that this plugin is fixed to |

## Limits

- A match shows that DataCite links an author or contributor to The University of Texas Health Science Center at San Antonio. It does not show that the work is in the university's own repository, is peer reviewed or is free to read.
- Many records name no university ID, so a short list does not mean that there is little research.
- The university does not run or endorse this plugin.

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

Your search words and record IDs go to the hosted service and to DataCite. The service may count calls and failures. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
