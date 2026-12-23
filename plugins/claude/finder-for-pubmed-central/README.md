# Finder for PubMed Central for Claude

Search PubMed Central articles or check a PMCID. Public citation metadata with source links, not full text.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-pubmed-central@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for PubMed Central to search for “FAIR guiding principles”. Check the first result and cite it.

Results list the newest articles first, so an older paper may not be on the first page. Use a PMCID such as PMC4792175, not a PubMed PMID. Never give medical advice from metadata.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
