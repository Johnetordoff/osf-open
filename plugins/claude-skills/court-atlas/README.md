# Court Atlas

Find the official source for opinions of U.S. federal, state, territorial and specialized courts, with access notes. An offline directory of 277 entries, not a case search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install court-atlas@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. The directory is included and works offline with Python 3.10 or newer. No account or API key is needed. Start a new session after installing.

## Try it

> Where does the First Circuit publish its opinions, and what does access require?

> Find the official court site for Alaska.

> Which source covers immigration appeals decisions?

## How it works

Claude looks up the included directory by court name, code or place and gives the official link and what access requires. You can use a short name, such as EDNY, N.D. Cal. or 9th Cir. For most federal courts the link opens that court's opinions on GovInfo, by year. For the others it opens the court's own site. The script can show its notices in Arabic, Chinese, English, French, Russian or Spanish.

## Limits

It lists where courts publish. It does not search cases, read opinions, open dockets or give legal advice. Check every authority at the official source. PACER charges fees and is never used.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Python 3.10 or newer is needed | In Claude Code, update Python on your computer. In Claude chat or Cowork, turn on code execution under Settings > Capabilities. |
| No court is found | Try the state, the court's full name or a short name such as EDNY or 9th Cir. |
| The link leads to a court's home page | GovInfo does not list that court. Look for “Opinions” on the court's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Nothing leaves your device. The directory and any feed file you choose are read locally. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
