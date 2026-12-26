# Finder for Middle Tennessee State University Records in JEWLScholar

Search public Middle Tennessee State University records in JEWLScholar and check an exact record. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-mtsu-jewlscholar@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Use Finder for Middle Tennessee State University Records in JEWLScholar to search for “Tennessee”. Check the first result and cite it.

> What does Middle Tennessee State University Records in JEWLScholar have on “Tennessee”? Give the title, date and link of each record.

> Show me the next page of Middle Tennessee State University Records in JEWLScholar results for “Tennessee”.

## Tools

| Tool | What it does |
| --- | --- |
| `search` | Searches by public keywords |
| `lookup` | Checks one record by its exact ID |

## Limits

It covers one repository or collection, not the whole university. A search reads one page of titles at a time, so ask for the next page to see more.

The institution behind this source does not run or endorse the plugin.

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

Your search words and record IDs go to the hosted service and the source it queries. The service may count calls and failures. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
