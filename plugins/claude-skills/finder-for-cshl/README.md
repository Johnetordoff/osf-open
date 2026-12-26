# Finder for Cold Spring Harbor Laboratory

Find items in the Cold Spring Harbor Laboratory repository and check an exact record. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-cshl@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find Cold Spring Harbor Laboratory repository items on the history of biotechnology.

> Check https://repository.cshl.edu/id/eprint/28376/ and cite it.

> List three Cold Spring Harbor Laboratory repository items by Barbara McClintock, with dates and links.

## How it works

Claude searches the source's own pages, opens each record and checks its ID and title there before citing it. You get up to five checked records at a time.

## Limits

The repository site can be slow. A record does not mean the full text or data is open.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude does not open the source | Keep web search on and ask again. Some sites refuse automated visits. Then open the link yourself. |
| A record can't be confirmed | Give the exact ID or link. Claude does not cite a record that it could not open. |
| No matches | Try fewer or simpler words. No match does not prove that nothing exists. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words go to the search and pages Claude opens. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
