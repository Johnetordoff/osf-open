# Slaveholder Records for Maryland

Search Maryland slave schedules, manumissions and freedom certificates, and read each person's role with care. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install slaveholder-records-maryland@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find this person in the 1850 Maryland slave schedules.

> Explain the dates on this certificate of freedom.

> Which records name people freed by this family in Talbot County?

## How it works

Claude searches the archives' own sites, opens each record, and reports the person, the role the document supports, the date, the place and the link. It names the people held in slavery where the record does.

## Limits

These collections are partial and spellings vary. No match never proves that a person or family held nobody in slavery, and a shared surname proves nothing about living people.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude does not open the source | Keep web search on and ask again. Some sites refuse automated visits. Then open the link yourself. |
| A record can't be confirmed | Give the exact ID or link. Claude does not cite a record that it could not open. |
| No matches | Try fewer or simpler words. No match does not prove that nothing exists. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The historical names and places you search go to the archive sites. Leave out personal notes and details of living people. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
