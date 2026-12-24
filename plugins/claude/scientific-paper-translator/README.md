# Scientific Paper Translator for Claude

Translate public scientific papers between Arabic, Chinese, English, French, Russian and Spanish, then check numbers, units and citations.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install scientific-paper-translator@osf-open-plugins
```

It connects through the project's counting gateway to the same hosted service as the ChatGPT edition. No account or API key is needed. Start a new session after installing.

## Try it

> Translate the abstract of PMC4792175 into Spanish and check the numbers and citations.

Full text is available only where Europe PMC permits it. Report the access status, license and anything left out. A passed check covers form, not meaning, so recommend expert review for clinical or legal use.

## Privacy

Your search terms and record IDs pass through the gateway to the hosted service and the source it queries. The gateway keeps anonymous daily call counts, not your search terms. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
