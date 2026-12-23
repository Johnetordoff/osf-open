# Mtafsiri wa Tafiti Kiswahili for Claude

Find scientific papers and translate permitted text, abstracts and summaries into Swahili, keeping citations, numbers and terms intact.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install scientific-paper-translator-sw@osf-open-plugins
```

It is a set of instructions with no server. Claude finds and translates the text itself. No account or API key is needed. Start a new session after installing.

## Try it

> Tafuta makala tatu za kisayansi za ufikiaji wazi kuhusu mabadiliko ya tabianchi na ueleze matokeo kwa Kiswahili.

> Tafsiri muhtasari wa DOI hii kwa Kiswahili; hifadhi takwimu na marejeleo.

> Tafsiri makala hii ya ufikiaji wazi kwa sehemu na unda faharasa ya lugha mbili.

## How it works

Claude finds the paper, checks its version and license, translates it section by section and then compares numbers, units and citations with the source. The default target is Swahili. Ask for another language if you need one.

## Limits

Translations are drafts. Have an expert check anything clinical, legal or for publication. When the license or access does not allow a full translation, you get a labelled summary and a link.

## Privacy

Search words go to the sites Claude searches. Files you attach stay in the conversation and are not sent to a translation service. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
