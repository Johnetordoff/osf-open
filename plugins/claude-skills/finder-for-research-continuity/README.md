# Finder for Research Continuity for Claude

Rank research data, code and documents that need a backup or a new owner before access ends. Works offline, with an optional check of a public GitHub repository.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-research-continuity@osf-open-plugins
```

The check is a small Python script. It needs Python 3.10 or newer and works offline. It contacts api.github.com only if you name a public repository. No account or API key is needed. Start a new session after installing.

## Try it

> Which project files need a handoff in the next 30 days?

> Flag datasets without a new owner or a confirmed backup.

> Check whether this public code repository is archived and draft a handoff checklist.

## How it works

Describe up to 25 items by type, with the date access ends and whether each has a backup, a new owner and permission to export. Claude ranks them and says what to settle first.

## Limits

It relies on what you tell it. It moves no files, changes no accounts and does not test a backup. Confirm permission with whoever is responsible for the material.

## Privacy

Nothing is sent anywhere unless you name a public GitHub repository. Use item numbers instead of personal details. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
