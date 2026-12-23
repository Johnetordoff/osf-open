# Finder for OSF Registrations for Claude

Search public OSF registrations and check a registered study plan. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-osf-registrations@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Use Finder for OSF Registrations to search for “scoping review protocol”. Check the first result and cite it.

A registration is a plan and does not show that a study followed it. The Center for Open Science does not operate or endorse this Finder. Use `get_contributors` for credit, `get_citation` for the source citation and `list_providers` for community IDs. Leave `shareAnonymousUsage` unset unless the user explicitly opts in to usage measurement.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
