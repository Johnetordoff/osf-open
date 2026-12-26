# Finder for Missing Data & Code

Turn a data availability statement into a checklist of datasets, code and supplements, then check their DOI and GitHub records. Does not open files or test whether results reproduce.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-missing-data-code@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org, api.datacite.org and api.github.com. No account or API key is needed. In Claude chat or Cowork, first allow those sites under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Turn my availability statement into a checklist of datasets, code and supplements.

> Show which repositories resolved and which need follow-up.

> Flag code links that point to a paper instead of a software record.

## How it works

Claude pulls possible DOIs and GitHub links out of your text on your own device, asks you to confirm them, then checks up to 12 public records. It flags missing items, dead links and records of the wrong kind.

## Limits

A record that exists does not prove the files are open, complete or usable. Nothing is downloaded or run.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.crossref.org`, `api.datacite.org` and `api.github.com` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| A link is not picked up | Paste the DOI or address on its own line. Claude shows you the list before it checks anything. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Only the identifiers you confirm go to Crossref, DataCite or GitHub. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
