# Finder for Reuse Rights

Check the license evidence for papers, datasets and software, and draft conditional credit lines. Flags figures and versions that need their own check. Not legal clearance.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-reuse-rights@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org, api.datacite.org and api.github.com. No account or API key is needed. In Claude chat or Cowork, first allow those sites under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Find the license evidence for the published version of this paper and draft a credit line.

> Flag figures that need their own credit check.

> Separate text-mining permission from the article's reuse terms.

## How it works

Claude reads license records for up to 12 public DOIs or GitHub repositories. It keeps the published version, the accepted manuscript and text-mining terms apart, and drafts a credit line only when the evidence agrees.

## Limits

This is evidence, not permission or legal advice. Free access is not a license. A figure or file can have terms of its own.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.crossref.org`, `api.datacite.org` and `api.github.com` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| The license is unknown | The publisher may not have reported it. Read the license on the paper's own page, or ask the publisher. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Only the identifiers you confirm go to Crossref, DataCite or GitHub. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
