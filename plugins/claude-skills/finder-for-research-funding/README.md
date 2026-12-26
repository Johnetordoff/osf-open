# Finder for Research Funding

Search open Grants.gov opportunities by topic, sorted by closing date, with missing deadlines flagged. Confirm eligibility and terms with the agency.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-research-funding@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The checks are small Python scripts. They need Python 3.10 or newer and access to api.grants.gov. No account or API key is needed. In Claude chat or Cowork, first allow that site under Settings > Capabilities. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Find open U.S. education funding opportunities.

> Sort the results by closing date and flag unknown deadlines.

> List the eligibility points a university should check before applying.

## How it works

Claude searches posted opportunities for one short topic, checks the first ten and lists the number, agency, closing date and official link for each.

## Limits

First ten results only, from U.S. federal sources. It does not decide whether you are eligible. Deadlines and terms change, so check the official notice.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach the site | In Claude chat or Cowork, allow `api.grants.gov` under Settings > Capabilities, then ask again. |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| Requests are limited | Wait for the time that Claude gives. It does not try another way around the limit. |
| Nothing is found | Use one or two topic words. Only open and forecast U.S. federal grants are listed. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Only the topic goes to Grants.gov. Do not include proposal text. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
