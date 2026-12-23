# Finder for Retractions & Corrections for Claude

Check a list of DOIs for retractions, corrections, withdrawals and expressions of concern in Crossref. See each notice, the paper it affects and anything left unchecked.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-retractions@osf-open-plugins
```

The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Check these DOIs for publication notices before I submit: 10.1088/1361-6595/aaebdb, 10.1088/1361-6595/ab245f.

> Show which entries are notices and which papers received them.

> List the references you could not check and what I should do by hand.

## How it works

Claude checks up to 50 DOIs at a time and keeps your reference order. Repeated DOIs use one request. It separates the paper a notice affects from the notice itself, and lists every entry it could not check.

## Limits

Crossref's coverage of corrections and concerns is incomplete. “No linked notice found” does not mean a paper is sound. Read the notice before you act on it.

## Privacy

The DOIs you choose go to Crossref. Your manuscript text does not. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
