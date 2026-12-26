# Finder for Monell Chemical Senses Center

Search PubMed articles by Monell Chemical Senses Center authors on taste and smell, and check an exact PubMed ID. Metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-monell@osf-open-plugins
```

It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find recent Monell papers on olfactory function. Give the PubMed ID and link for each.

> Check PubMed ID 42773557 and cite it.

> Find five Monell papers on taste receptors. Give the journal, date and link of each.

## What it covers

PubMed records in Europe PMC where an author affiliation names Monell Chemical Senses. Papers whose record lists no affiliation are missed. The center also keeps a [publications page](https://monell.org/publications/).

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `monell_search` | `query` (required), `limit` (1–10, default 5), `page` (1–25, default 1) | Matching records from PubMed records in Europe PMC with a Monell author affiliation |
| `monell_record` | `id` (required), `refresh` | One record, checked by its exact ID |

Search example:

```json
{
  "query": "olfactory",
  "limit": 5
}
```

Lookup example:

```json
{
  "id": "42773557"
}
```

**What you get:** Title, PubMed ID, authors, journal, date and DOI. A lookup adds the start of the abstract.

`omittedCount` and `warnings` report rows that could not be verified. `hasMore: null` means the source gave no total.

## Limits

Articles only, and only those whose PubMed record names the center. It does not return full text. [Source documentation](https://europepmc.org/RestfulWebService)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The tools are missing | Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new session. |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| A record can't be confirmed | Copy its ID unchanged from a search. It may also be private or outside this source. |
| Requests are limited or paused | Wait for the time that the message gives before you ask again. |
| The source can't be reached | Try again later. If it lasts, open the record on the source's own site. |
| A result could not be verified | The source answered in an unexpected way. Open the record there before you cite it. |

Still stuck? [Open an issue](https://github.com/Johnetordoff/osf-open/issues). Leave out private details.

## Privacy

Your search words and record IDs go straight to www.ebi.ac.uk. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
