# Finder for OSF Preprints for Claude

Search public OSF preprints and check an exact preprint version. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-osf-preprints@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for OSF Preprints to search for “displacement shelters”. Check the first result and cite it.

Keep the version suffix, such as hy927_v1. Preprints may not be peer reviewed. The Center for Open Science does not operate or endorse this Finder. Use `get_contributors` for credit, `get_citation` for the source citation and `list_providers` for community IDs. Leave `shareAnonymousUsage` unset unless the user explicitly opts in to usage measurement.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
