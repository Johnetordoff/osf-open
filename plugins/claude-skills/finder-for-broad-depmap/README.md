# Finder for Broad Institute DepMap for Claude

Find Broad Institute DepMap releases and datasets and check an exact version. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-broad-depmap@osf-open-plugins
```

It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find the DepMap 22Q2 public release and cite it with its DOI.

> Which DepMap release should I cite for CRISPR gene effect data, and how?

## How it works

Claude searches the source's own pages, opens each record and checks its ID and title there before citing it. You get up to five checked records at a time.

## Limits

It finds and cites releases. It does not analyze DepMap data, and a dependency score is not clinical evidence.

## Privacy

Your search words go to the search and pages Claude opens. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
