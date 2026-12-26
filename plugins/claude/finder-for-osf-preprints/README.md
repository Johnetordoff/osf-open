# Finder for OSF Preprints

Search public OSF preprints and check an exact preprint version. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-osf-preprints@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Use Finder for OSF Preprints to search for “displacement shelters”. Check the first result and cite it.

> Check hy927_v1 in OSF Preprints and cite it.

> Find three OSF Preprints records about “displacement shelters” and list their authors and links.

## Tools

| Tool | What it does |
| --- | --- |
| `search_preprints` | Searches by public keywords |
| `get_preprint` | Checks one record by its exact ID |
| `get_contributors` | Lists the people credited on a record |
| `get_citation` | Gives the citation that OSF provides |
| `list_providers` | Lists the preprint communities and their IDs |

## Limits

Preprints may not be peer reviewed, and each version has its own ID, such as hy927_v1. Results are public metadata. The Center for Open Science does not operate or endorse this Finder.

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
