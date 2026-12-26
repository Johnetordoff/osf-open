# Finder for Boston Children's Hospital GEO

Find GEO datasets submitted by Boston Children's Hospital and check an exact accession. Works through Claude's own web search.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-boston-childrens-geo@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It is a guide with no server. Claude uses its own web search and page reading, so keep those on. No account or API key is needed. Start a new session after installing.

## Try it

> Find Boston Children's Hospital GEO datasets on transplant patients.

> Check GSE282427 and cite it.

> Which organism does GSE282427 cover, and how many samples does it have?

## How it works

Claude searches the source's own pages, opens each record and checks its ID and title there before citing it. You get up to five checked records at a time.

## Limits

GEO descriptions only. A dataset page can link to raw data with its own access rules. Mentions of the institution by other submitters are left out.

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
