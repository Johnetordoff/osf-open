# OSF Open

Explore public OSF research and trace a study to its source.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install osf-open@osf-open-plugins
```

It works in Claude chat, Cowork and Claude Code. It needs Python 3.12 or newer where Claude runs it, with no other packages, and no account or API key. Start a new session after installing.

## Try it

> Find a preprint about magic tricks and tell me how the researchers tested memory.

> Show me the contributors and code files for https://osf.io/ywsdm/.

> Find a registration about sleep and memory. When was it registered, and does it link to a paper?

## How it works

Claude finds the record, checks its exact ID and version, and cites it with a link. The review skill compares a registered plan with a paper that you name or paste, and says what the public record does not show.

In Claude chat and Cowork, the skill reads OSF with a small script. Allow `api.osf.io` under Settings > Capabilities first. In Claude Code, the four tools below start as well.

## Tools

| Tool | What it does |
| --- | --- |
| `osf_search` | Searches public OSF projects, registrations or preprints by title words |
| `osf_fetch` | Reads one public record, with its dates, DOI, study links and registration answers |
| `osf_files` | Lists the files and folders of a public record |
| `osf_contributors` | Lists the people credited on a record, in order |

## Limits

- It reads public details and never opens a file, signs in or changes a record.
- A registration is a plan and does not show that a study followed it. Preprints may not be peer reviewed.
- Search matches titles, so try other title words if a study is missing.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Claude can't reach OSF | In Claude chat or Cowork, allow `api.osf.io` under Settings > Capabilities, then ask again. |
| The tools are missing | Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go to `api.osf.io`. The plugin never asks for an OSF password. Do not paste view-only links. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
