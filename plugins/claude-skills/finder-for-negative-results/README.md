# Finder for Negative Results

Find papers whose titles report null results, and check a candidate by its DOI. A title match is a lead, so read the full study before you use it.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-negative-results@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. In Claude chat or Cowork, first allow that site under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Find reports that mention null results in psychology.

> Check the DOI of this candidate paper and show the exact title.

> Flag titles that may discuss publication bias instead of original results.

## How it works

Claude sends one search to Crossref and screens up to eight titles for null-result wording in six languages. It separates possible commentary and methods papers from studies to read.

## Limits

One page of results, screened by title. A null test does not show that there is no effect, and no matches does not mean no such studies exist.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.crossref.org` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| Nothing is found | Titles often leave out a null result. Try another word for the topic, or give the DOI of a paper you know. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The topic or DOI you choose goes to Crossref. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
