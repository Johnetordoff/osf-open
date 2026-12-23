# Finder for Leiden University and LUMC collections for Claude

Search public Leiden University and LUMC research records in Leiden Repository through the OpenAIRE index and check an exact record. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-leiden@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for Leiden University and LUMC collections to search for “klimaat”. Check the first result and cite it.

Set locale to one of nl, en and use the same value for the record check. It sets the interface language. Keep original titles; do not present your own translation as the source title. Coverage is what OpenAIRE has indexed for this repository.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
