# Finder for Study Families for Claude

Trace links between preprints, articles and registrations, and flag shared trial numbers or repeated DOIs before you pool results.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-study-families@osf-open-plugins
```

The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org and api.datacite.org. No account or API key is needed. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Show which of these preprints and journal articles link to each other.

> Build a timeline of the publication versions.

> Flag shared trial numbers before I pool the results.

## How it works

Claude reads the published links between up to 12 public DOIs, puts the versions on a timeline, and flags repeated DOIs and shared trial numbers.

## Limits

A shared number, title or author does not prove shared participants, and a missing link does not prove the studies are separate. You decide what to include.

## Privacy

Only the identifiers you confirm go to Crossref or DataCite. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
