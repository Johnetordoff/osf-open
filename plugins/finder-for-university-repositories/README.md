# Finder for University Repositories

Find university repositories by institution or name and check public research citations within one selected source.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-university-repositories@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

In Codex, use `codex plugin marketplace add Johnetordoff/osf-open`, then `codex plugin add finder-for-university-repositories@osf-open-plugins`. For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py).

## Try it

> Find Temple University’s TUScholarShare, search for climate, then verify and cite the first record.

> Which repositories does Yale University have? Say which of them you can search.

> Find the repository at www.aiddata.org and tell me who runs it.

## How it works

1. Ask for a university, a repository name or a bare website such as `www.aiddata.org`. You can add a two-letter country code. Each page lists up to ten repositories.
2. Pick one repository, then search it with a few public words.
3. Check a record by its ID before you cite it. The search returns titles, dates and up to twelve names.

`localFinder` in a result names the plugin made for that repository. It does not mean that you have it installed.

## Tools

| Tool | What it does |
| --- | --- |
| `find_repositories` | Looks up a repository by university, name, website, source ID or Finder name. Works offline |
| `university_search` | Searches one repository by public keywords. Returns up to three records |
| `university_record` | Checks one record by the exact ID that a search returned |

## Limits

- An entry in the directory shows that an index lists the repository. It does not prove who owns it or that it is online.
- “Directory only” entries can't be searched here. Use the repository's own site.
- OpenAlex and OpenAIRE hold part of each repository, so an empty result does not mean that nothing exists. OpenAlex also limits how many anonymous requests you can make each day.
- If some matches can't be verified, the result says how many were left out. If authors are missing, check the original page before citing.
- The universities and repositories listed here do not run or endorse this plugin.

## Where the list comes from

The directory was compiled on 20 December 2026 and has 15,346 entries. Of these, 8,381 are likely linked to a university, college or research center. One repository can appear in two indexes. The plugin never opens a website from the list.

- [OpenAlex sources](https://openalex.org/), CC0, limited to repositories.
- P. Manghi et al., [OpenAIRE Graph v12.0.0](https://doi.org/10.5281/zenodo.23496168), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), limited to institutional and education-linked data repositories, with some names shortened.
- [ROR v2.17](https://doi.org/10.5281/zenodo.25205091), CC0, for the links to education.
- The public lists of [Dataverse](https://dataverse.org/installations/), [DSpace](https://dspace.org/registry/) and [APIs.io](https://apis.io/), and pages of the institutions.

The MIT license covers the code. Each source's own terms still apply to its data. [How the list is built and checked](https://github.com/Johnetordoff/osf-open/tree/main/university)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

The directory lookup stays on your computer. A search or record check sends your words or the ID to OpenAlex, OpenAIRE, DataCite or, for LibraData, the University of Virginia. They may keep logs. The plugin saves nothing. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
