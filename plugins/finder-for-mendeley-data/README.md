# Finder for Mendeley Data

Search Mendeley Data records indexed by DataCite or check a dataset DOI. Results cover public DataCite metadata only, with links to the source.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-mendeley-data@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

In Codex, use `codex plugin marketplace add Johnetordoff/osf-open`, then `codex plugin add finder-for-mendeley-data@osf-open-plugins`. For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py).

## Try it

> Find three Mendeley Data records on wind speed. Include titles and DOI links.

> Look up 10.17632/by74pydg42.1. Give the creators, publication year, version and publisher, with its DOI link.

> Give me BibTeX for 10.17632/by74pydg42.1 and tell me what is missing from it.

## How it works

1. **Search** with a few public words. For more results, ask for the next page. The answer says how many matches it left out because it could not verify them.
2. **Check** a record by its ID before you use it. Use a DOI, a doi.org link or a Mendeley Data page address. Keep the version number at the end. The check adds the abstract and the publisher, where DataCite has them.
3. **Cite** the record with its title, authors, DOI, version and date.

## Tools

| Tool | Input | What it does |
| --- | --- | --- |
| `mendeley_data_search` | `query`, optional `limit` (1–10) and `page` (1–25) | Searches Mendeley Data by public words |
| `mendeley_data_record` | `id` | Checks one record by its exact ID |
| `mendeley_data_cite` | `id`, optional `format`: `json`, `apa`, `bibtex` or `ris` | Prepares a citation and says what is missing |
| `mendeley_data_compare` | `first`, `second` | Puts the details of two records side by side |
| `mendeley_data_edit_draft` | `id`, `changes` | Shows proposed changes to a citation beside the source |

For example, search with `{"query": "wind speed", "limit": 3}`, check with `{"id": "10.17632/by74pydg42.1"}` and draft with `{"id": "10.17632/by74pydg42.1", "changes": {"title": "Proposed title"}}`. Exact lookups also take `refresh`. Every tool takes `language`: `en`, `ar`, `zh`, `fr`, `ru` or `es`.

## Citations and drafts

You can get the plain details, an APA-style citation, BibTeX or RIS. If the title or part of the author list is missing, BibTeX and RIS are held back and the answer says why.

To try a correction, ask for a draft with a new title, author list, date, version, publisher or note. The draft shows each change beside the source's value. The DOI, link, access and license always stay the source's own. Nothing is saved or sent to the repository, and exported drafts are marked as unverified.

## Limits

- It covers Mendeley Data records that DataCite lists, not the whole repository.
- It returns no file list and no access status. Confirm the license on the dataset page.
- Missing details stay unknown. A partial list of authors or files says so.
- Checked records stay in memory for up to five minutes. Ask Claude to refresh one if you need the current source data.
- Mendeley Data does not run or endorse this plugin.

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

Your search words and record IDs go straight to `api.datacite.org`. The plugin keeps no search history. Your AI app and the source may keep logs. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
