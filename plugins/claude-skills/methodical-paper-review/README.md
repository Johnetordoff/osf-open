# Methodical Paper Review

Critically review a published journal paper: methods, bias, statistics, uncertainty and claims, with a check for retraction notices. Gives findings in words, never a score.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install methodical-paper-review@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. In Claude chat or Cowork, first allow that site under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Review this published paper. How far do its results support the main claim? 10.1371/journal.pone.0000308

> Check the statistics in Table 2 against the text.

> Do the printed SEM and minimum detectable change values in this paper agree?

## How it works

Claude confirms the published version, checks Crossref for notices, reads the methods and results, traces the main claim back to the evidence and rechecks the printed numbers. Each finding points to a section or table.

## Limits

Scoring runs only in the ChatGPT edition, so this one reports findings in words. It does not review drafts or preprints, rate people or design studies.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.crossref.org` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| Claude can't open the paper | Attach the PDF, or paste the parts that you may share. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The DOI goes to Crossref, and Claude opens the pages it reads. Do not share private drafts. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
