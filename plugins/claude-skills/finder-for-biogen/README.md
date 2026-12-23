# Finder for Biogen Clinical Research for Claude

Find clinical trials with Biogen as the lead sponsor and check an exact NCT number. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-biogen@osf-open-plugins
```

It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find Biogen trials on spinal muscular atrophy. Give the NCT number and status for each.

> Check NCT02594124. Is Biogen the lead sponsor?

## How it works

Claude searches the source's own pages, opens each record and checks its ID and title there before citing it. You get up to five checked records at a time.

## Limits

A registration does not show that a treatment works. Patient-level data needs an application through Vivli, which this plugin never submits. Not medical advice.

## Privacy

Your search words go to the search and pages Claude opens. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
