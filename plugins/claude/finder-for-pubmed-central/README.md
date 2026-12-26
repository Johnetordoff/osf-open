# Finder for PubMed Central

Search PubMed Central articles or check a PMCID. Public citation metadata with source links, not full text.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-pubmed-central@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Use Finder for PubMed Central to search for “FAIR guiding principles”. Check the first result and cite it.

> Check PMC5086170 in PubMed Central and cite it.

> Find three PubMed Central records about “FAIR guiding principles” and list their authors and links.

## Tools

| Tool | What it does |
| --- | --- |
| `pubmed_central_search` | Searches by public keywords |
| `pubmed_central_record` | Checks one record by its exact ID |

## Limits

Results list the newest articles first, so an older paper may not be on the first page. Use a PMCID such as PMC4792175, not a PubMed ID. Nothing here is medical advice.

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
