# Finder for Boston Children's Hospital GEO for Claude

Find GEO datasets submitted by Boston Children's Hospital and check an exact accession. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-boston-childrens-geo@osf-open-plugins
```

It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find Boston Children's Hospital GEO datasets on transplant patients.

> Check GSE282427 and cite it.

## How it works

Claude searches the source's own pages, opens each record and checks its ID and title there before citing it. You get up to five checked records at a time.

## Limits

GEO descriptions only. A dataset page can link to raw data with its own access rules. Mentions of the institution by other submitters are left out.

## Privacy

Your search words go to the search and pages Claude opens. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
