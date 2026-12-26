# Finder for Harvard Dataverse

Search Harvard Dataverse datasets by topic or look up a public DOI. Check the published version, authors, license and file metadata.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-harvard-dataverse@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

In Codex, use `codex plugin marketplace add Johnetordoff/osf-open`, then `codex plugin add finder-for-harvard-dataverse@osf-open-plugins`. For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py).

## Try it

> Find three public Harvard Dataverse datasets about elections. Include DOI links and publication dates if available.

> Look up Harvard Dataverse DOI 10.7910/DVN/TJCLKP. Give its published version, available reuse terms and the first three listed files with restriction flags.

> Give me an APA citation for 10.7910/DVN/TJCLKP and tell me what is missing from it.

## How it works

1. **Search** with a few public words. For more results, ask for the next page. The answer says how many matches it left out because it could not verify them.
2. **Check** a record by its ID before you use it. Use a DOI, a doi.org link or a dataset page address. The check reads the latest published version, never a draft. It gives the version number, the terms of use, part of the abstract and up to 25 files with their sizes and restrictions.
3. **Cite** the record with its title, authors, DOI, version and date.

## Tools

| Tool | Input | What it does |
| --- | --- | --- |
| `harvard_dataverse_search` | `query`, optional `limit` (1–10) and `page` (1–25) | Searches Harvard Dataverse by public words |
| `harvard_dataverse_record` | `id` | Checks one record by its exact ID |
| `harvard_dataverse_cite` | `id`, optional `format`: `json`, `apa`, `bibtex` or `ris` | Prepares a citation and says what is missing |
| `harvard_dataverse_compare` | `first`, `second` | Puts the details of two records side by side |
| `harvard_dataverse_edit_draft` | `id`, `changes` | Shows proposed changes to a citation beside the source |

For example, search with `{"query": "elections", "limit": 3}`, check with `{"id": "10.7910/DVN/TJCLKP"}` and draft with `{"id": "10.7910/DVN/TJCLKP", "changes": {"title": "Proposed title"}}`. Exact lookups also take `refresh`. Every tool takes `language`: `en`, `ar`, `zh`, `fr`, `ru` or `es`.

## Citations and drafts

You can get the plain details, an APA-style citation, BibTeX or RIS. If the title or part of the author list is missing, BibTeX and RIS are held back and the answer says why.

To try a correction, ask for a draft with a new title, author list, date, version, publisher or note. The draft shows each change beside the source's value. The DOI, link, access and license always stay the source's own. Nothing is saved or sent to the repository, and exported drafts are marked as unverified.

## Limits

- A DOI can lead to a newer version later, so note the version and its release date.
- See the dataset page for older versions, all files and current restrictions.
- Missing details stay unknown. A partial list of authors or files says so.
- Checked records stay in memory for up to five minutes. Ask Claude to refresh one if you need the current source data.
- Harvard Dataverse does not run or endorse this plugin.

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

Your search words and record IDs go straight to `dataverse.harvard.edu`. The plugin keeps no search history. Your AI app and the source may keep logs. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
