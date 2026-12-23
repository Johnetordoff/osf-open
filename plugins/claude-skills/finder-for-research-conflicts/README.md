# Finder for Research Conflicts for Claude

Compare the funders and affiliations on a published paper with organizations named in public disclosures. Flags shared names. Makes no misconduct findings.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-research-conflicts@osf-open-plugins
```

The checks are small Python scripts. They need Python 3.10 or newer and access to api.crossref.org. No account or API key is needed. If Claude cannot run Python or reach the site, it says which check was not done. Start a new session after installing.

## Try it

> Which organizations are listed as funders on this DOI?

> Compare the organization names across these three disclosure lists.

> Flag missing disclosure evidence for editorial review.

## How it works

Claude reads the funders and affiliations for one DOI from Crossref, adds the public organization names you supply, and shows exact matches after tidying spacing and case. It also works offline with your lists alone.

## Limits

It compares names, not people. A shared name does not prove a conflict, and no match does not rule one out. Abbreviations need a check by hand.

## Privacy

Only the DOI goes to Crossref. The lists you supply stay on the device that runs the check. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
