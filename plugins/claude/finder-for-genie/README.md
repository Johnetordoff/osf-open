# Finder for AACR Project GENIE for Claude

Search AACR Project GENIE release documentation and public literature citations and check an exact record. Public metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-genie@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for AACR Project GENIE to search for “precision medicine”. Check the first result and cite it.

Set collection to release for official release documentation or to publications for public citations, and use the same value for the record check. No clinical or patient data is available. Never give medical advice from metadata.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
