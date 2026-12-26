# Finder for BLS Surveys and Series for Claude

Search Bureau of Labor Statistics surveys and series and check an exact record. Public metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-bls@osf-open-plugins
```

It runs on your computer and needs Python 3.12 or newer, with only the standard library. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for BLS Surveys and Series to search for “consumer price”. Check the first result and cite it.

Search matches survey names or abbreviations. A series record returns up to 12 observations; cite the series ID and period. BLS sets a daily limit per network address. If it is reached, try again the next day.

## Privacy

Your search terms and record IDs go straight to the source API. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
