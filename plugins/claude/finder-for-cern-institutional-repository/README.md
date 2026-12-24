# Finder for CERN Repository for Claude

Search public research records in the CERN Repository through DataCite and check an exact record. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-cern-institutional-repository@osf-open-plugins
```

It runs on your computer and needs Python 3.12 or newer, with only the standard library. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for CERN Repository to search for “detector”. Check the first result and cite it.

A search returns up to three records whose DataCite DOI leads to repository.cern. Videos, records without a DOI and records still in the older CERN Document Server are not covered. Metadata does not establish that files are open to download.

This plugin is independent. The institution behind the repository does not run or endorse it.

## Privacy

Your search terms and record IDs go straight to DataCite (`api.datacite.org`). Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
