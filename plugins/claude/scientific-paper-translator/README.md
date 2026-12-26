# Scientific Paper Translator

Translate public scientific papers between Arabic, Chinese, English, French, Russian and Spanish, then check numbers, units and citations.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install scientific-paper-translator@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.

## Try it

> Translate the abstract of PMC4792175 into Spanish and check the numbers and citations.

> Read PMC4792175 and translate it into French, section by section. Tell me if any part is missing.

> Check this translation against the original and list every number, unit or citation that changed.

## Tools

| Tool | What it does |
| --- | --- |
| `translate_whole_paper` | Fetches a public paper page by page for Claude to translate |
| `get_paper_text` | Reads a public abstract or permitted full text |
| `translate_alternative_passage` | Prepares a second version of a short public passage |
| `check_scientific_translation` | Compares numbers, units, equations and references |
| `prepare_scientific_translation` | Prepares a passage you may share for translation |

## Limits

Full text is available only where Europe PMC permits it. A passed check covers numbers, units and citations, not meaning, so have an expert review anything clinical or legal.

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
