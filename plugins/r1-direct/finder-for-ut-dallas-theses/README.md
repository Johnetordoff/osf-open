# Finder for UT Dallas Theses

Search UT Dallas Theses and Dissertations (UT Dallas) and check one exact public record. Asks the source directly.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-ut-dallas-theses@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Use Finder for UT Dallas Theses to search for “speaker recognition”. Check one result by its ID and cite the source.

> Check 9927940413901421 in UT Dallas Theses and cite it.

> List five UT Dallas Theses records for “speaker recognition”, then the next five.

## Tools

| Tool | What it does |
| --- | --- |
| `utdallas_theses_direct_search` | Search with a few specific public keywords. Up to 10 results a page |
| `utdallas_theses_direct_record` | Reads one record by its exact ID and confirms that it belongs here |

## Limits

This covers the library's collection "UT Dallas Theses and Dissertations". Theses from before December 2020 may be missing. Some later ones, such as an honors thesis of 2025, are not in it either. Nor are the other collections of the Digital Repository.

Checked on 24 December 2026: search, exact lookup and page 2 worked, and a person confirmed one record's title on its public page. [See the check](https://github.com/Johnetordoff/osf-open/blob/main/r1-recovery/incidents/089-ut-dallas.md).

The university does not run or endorse this plugin.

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

Your search words and record IDs go straight to the university library's own catalog. If the source refuses, the plugin stops asking for at least an hour. To keep that pause after a restart, it saves host names and times in a small file in your cache folder, and no searches. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
