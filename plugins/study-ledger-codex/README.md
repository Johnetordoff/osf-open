# Study Ledger

Compare a public registration and preprint, check study links and dates, and find research materials through the Open Science Framework API.

## Install

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add study-ledger@osf-open-plugins
```

It uses a hosted service, so there is nothing else to install and no account or API key. Start a new session after installing. For another client, add `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/codex` as a remote MCP server without sign-in.

## Try it

> Does preprint kqxy8_v1 link to registration h79ws? Compare the dates and cite both records.

> Find two public OSF registrations with coastal in the title. Show their links.

> List the public files on OSF project ywsdm. Which files have a size available?

## Tools

| Tool | What it does |
| --- | --- |
| `osf_search` | Finds public projects, registrations and preprints by words from the title |
| `osf_fetch` | Reads one public record, with its dates, DOI, study links and registration answers |
| `osf_contributors` | Lists the people credited on a record, in order |
| `osf_files` | Lists public files and folders, without opening them |
| `osf_compare` | Checks whether a preprint links to a registration, compares the dates and screens the wording |

## Limits

- A link and a date do not show that the authors followed their plan. Read the original documents.
- Dates show when records were posted, not when data collection began.
- It reads public OSF records only. It never signs in, opens a file or changes a record.
- Search matches titles, so try other title words if a study is missing.
- Your AI app may charge for its own use. The plugin is free.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | Run `codex mcp list`. If the server is not there, install the plugin again and start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go to the hosted service on Cloudflare, which asks OSF. The service counts calls and failures and does not save your searches. No tracking ID is included. [Usage counts are optional](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/MEASURED_REMOTE.md). Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
