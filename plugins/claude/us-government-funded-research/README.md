# U.S. Government-Funded Research

Trace U.S. public research funding, awards and repository sponsors in six languages.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install us-government-funded-research@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Which US agencies are reported as funding work on perovskite solar cells? Cite the evidence.

> Do US agencies appear as funders of DOI 10.1038/sdata.2016.18? Show the evidence.

> Which US agency codes can I filter by? List the ones for health research.

## Tools

| Tool | What it does |
| --- | --- |
| `search_us_funded_research` | Finds funded works on a topic |
| `check_us_funding_doi` | Shows the funding reported for one paper |
| `trace_us_award` | Finds the works that name an award |
| `search_us_spending` | Searches grants and contracts |
| `us_funded_repositories` | Lists repositories with a public sponsor |
| `us_funding_agencies` | Lists agencies and their codes |
| `us_funding_sources` | Points to state, local and tribal portals |
| `us_funding_coverage` | Explains the scope and gaps |

## Limits

Funding comes from what papers and award lists report, so missing funding is unknown, not absent. A sponsored repository does not show that its contents were funded.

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
