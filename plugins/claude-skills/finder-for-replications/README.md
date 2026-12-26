# Finder for Replications

Find possible replications of a study and check whether one cites the original DOI. A citation alone does not show an independent replication.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-replications@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. In Claude chat or Cowork, first allow that site under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Find possible replications of ego depletion.

> Check whether this replication cites the original DOI.

> List the methods and sample details I need to compare.

## How it works

Claude sends one search to Crossref and screens up to eight titles for replication wording in six languages. For an exact DOI, it can look for the original study in the reference list the publisher deposited.

## Limits

Reference lists can be incomplete, so a missing citation proves nothing. A title match does not show that a replication succeeded or was independent.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.crossref.org` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| Nothing is found | Use the usual name of the effect, such as “ego depletion”, or give the DOI of the original study. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The topic or DOI you choose goes to Crossref. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
