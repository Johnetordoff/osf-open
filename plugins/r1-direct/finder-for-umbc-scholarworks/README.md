# Finder for ScholarWorks@UMBC

Search ScholarWorks@UMBC (University of Maryland, Baltimore County) and check one exact public record. Asks the source directly.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-umbc-scholarworks@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Use Finder for ScholarWorks@UMBC to search for “laser fault injection”. Check one result by its ID and cite the source.

> Find “Detecting Laser Fault Injection Attacks via Time-to-Digital Converter Sensors” in ScholarWorks@UMBC and cite it.

> List five ScholarWorks@UMBC records for “laser fault injection”, then the next five.

## Tools

| Tool | What it does |
| --- | --- |
| `umbc_scholarworks_search` | Search with a few specific public keywords. Up to 10 results a page |
| `umbc_scholarworks_record` | Reads one record by its exact ID and confirms that it belongs here |

## Limits



Checked on 24 December 2026: search, exact lookup and page 2 worked, and a person confirmed one record's title on its public page. [See the check](https://github.com/Johnetordoff/osf-open/blob/main/r1-recovery/incidents/133-umbc.md).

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

Your search words and record IDs go straight to the repository itself. If the source refuses, the plugin stops asking for at least an hour. To keep that pause after a restart, it saves host names and times in a small file in your cache folder, and no searches. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
