# Finder for Zenodo

Compare software and dataset releases on Zenodo, inspect public file metadata and cite the version you used.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-zenodo@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

In Codex, use `codex plugin marketplace add Johnetordoff/osf-open`, then `codex plugin add finder-for-zenodo@osf-open-plugins`. For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py).

## Try it

> Compare Zenodo records 8347255 and 10916799. Are they in the same version family, and which files changed?

> Find three public Zenodo datasets about coastal erosion. Show their dates, licenses and DOI links.

> Give me BibTeX for 10.5281/zenodo.10916799. Tell me which release the DOI identifies.

## How it works

1. **Search** with a few public words. You can ask for only datasets, software or publications, and for the newest first. The answer says how many matches it left out because it could not verify them.
2. **Check** the release you use. A record number, a Zenodo link or a DOI such as `10.5281/zenodo.10916799` works.
3. **Compare** two releases. The answer says whether they belong to the same family and which files were added, removed or changed, going by the checksums that Zenodo reports.
4. **Cite** the exact release. Zenodo also gives each family one DOI that always leads to the newest release. The answer tells the two apart.

## Tools

| Tool | Input | What it does |
| --- | --- | --- |
| `search_zenodo` | `query`, optional `type`, `sort`, `limit` (1–10), `page` (1–100) and `all_versions` | Searches public records by topic, author or title |
| `inspect_zenodo_record` | `record` | Checks one release: version, access, license and the public file list |
| `compare_zenodo_records` | `first`, `second` | Shows whether two releases belong together and what changed |
| `cite_zenodo_record` | `record`, `format`: `apa`, `bibtex` or `ris` | Prepares a citation for that release and says what is missing |
| `research_brief_zenodo` | `record` | Sums up the citation, access, missing details and version checks |
| `edit_draft_zenodo` | `record`, `changes` | Shows proposed changes to a citation beside the source |

For example, compare with `{"first": "8347255", "second": "10916799"}`, cite with `{"record": "10.5281/zenodo.10916799", "format": "bibtex"}` and draft with `{"record": "10.5281/zenodo.10916799", "changes": {"title": "Proposed title"}}`. Exact lookups also take `refresh`. Every tool takes `language`: `en`, `ar`, `zh`, `fr`, `ru` or `es`.

## Citations and drafts

You can get an APA-style citation, BibTeX or RIS. If the title or part of the author list is missing, BibTeX and RIS are held back and the answer says why.

To try a correction, ask for a draft with a new title, author list, date, version, publisher or note. The draft shows each change beside the source's value. The DOI, link, access and license always stay the source's own. Nothing is saved or sent to the repository, and exported drafts are marked as unverified.

## Limits

- It never opens or downloads a file. A checksum is what Zenodo reports, not something this plugin measured.
- If a file list or a checksum is missing, the comparison says unknown, not unchanged.
- Two releases in one family do not show that a result can be reproduced.
- Checked records stay in memory for up to five minutes. Ask Claude to refresh one if you need the current source data.
- Zenodo and CERN do not run or endorse this plugin.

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

Your search words and record IDs go straight to `zenodo.org`. The plugin keeps no search history. Your AI app and Zenodo may keep logs. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
