# Finder for Replications for Claude

Find possible replications of a study and check whether one cites the original DOI. A citation alone does not show an independent replication.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-replications@osf-open-plugins
```

The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Find possible replications of ego depletion.

> Check whether this replication cites the original DOI.

> List the methods and sample details I need to compare.

## How it works

Claude sends one search to Crossref and screens up to eight titles for replication wording in six languages. For an exact DOI, it can look for the original study in the reference list the publisher deposited.

## Limits

Reference lists can be incomplete, so a missing citation proves nothing. A title match does not show that a replication succeeded or was independent.

## Privacy

The topic or DOI you choose goes to Crossref. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
