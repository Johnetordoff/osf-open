# Traductor Científico Español

Find scientific papers and translate permitted text, abstracts and summaries into Spanish, keeping citations, numbers and terms intact.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install scientific-paper-translator-es@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It is a set of instructions with no server. Claude finds and translates the text itself. No account or API key is needed. Start a new session after installing.

## Try it

> Encuentra tres artículos científicos de acceso abierto sobre el cambio climático y resume sus resultados en español.

> Traduce al español el resumen de este DOI y conserva sus cifras y citas.

> Traduce este artículo de acceso abierto por secciones y crea un glosario bilingüe.

## How it works

Claude finds the paper, checks its version and license, translates it section by section and then compares numbers, units and citations with the source. The default target is Spanish. Ask for another language if you need one.

## Limits

Translations are drafts. Have an expert check anything clinical, legal or for publication. When the license or access does not allow a full translation, you get a labelled summary and a link.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The paper can't be opened | Attach the file, or paste text that you may share. |
| You get a summary instead of a translation | The license or the access does not allow a full translation. The answer links to the original. |
| A number or citation looks wrong | Ask Claude to compare that passage with the original again. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Search words go to the sites Claude searches. Files you attach stay in the conversation and are not sent to a translation service. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
