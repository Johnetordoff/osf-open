# American Research Plugin

Find U.S. research repositories, papers and datasets in six languages.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install american-research@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Find US repositories with coral reef data, then search them and cite two records.

> Which repositories does the University of Hawaii have, and which of them can you search?

> How many US repositories does the directory cover, and what does it leave out?

## Tools

| Tool | What it does |
| --- | --- |
| `find_us_repositories` | Finds repositories by institution, topic or address |
| `search_us_research` | Searches papers and datasets, in all or some repositories |
| `us_repository_coverage` | Explains the counts, sources and gaps |

## Limits

Directory entries can overlap, and results are samples of the pages that were indexed. A repository's location does not prove who wrote or funded a work.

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
