# Finder for Internet Archive

Search the Internet Archive for research items, read an item's metadata and file list, and check a backup against your own checksums. Public metadata with source links.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-internet-archive@osf-open-plugins
```

It runs on your computer and needs Python 3.12 or newer, with only the standard library. No account or API key is needed. Start a new session after installing.

For another local MCP client, run `python3` with the full path to [runtime.py](runtime.py). The included `mcp.json` holds the same command.

## Try it

> Find public domain books about botany on the Internet Archive from before 1900. Give the title, date and link for each.

> List the original files in the item principleofrelat00eins, with sizes and checksums.

> Compare this list of file names and MD5 values with my backup on archive.org. What is missing or different?

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `archive_search` | `query` (required), `collection`, `mediatype`, `year_from`, `year_to`, `limit` (1–50, default 10), `page` (1–200) | Matching public items |
| `archive_inspect` | `identifier` (required), `fields`, `refresh` | One item's public metadata, file count and size |
| `archive_files` | `identifier` (required), `source`, `offset`, `limit` (1–50, default 50), `refresh` | File names, sizes, MD5, SHA-1 and links |
| `archive_compare` | `identifier`, `expected` (required, 1–100 files), `refresh` | Match, mismatch, missing or unverified for each file |
| `archive_verify_file` | `identifier`, `name`, `sha256` (all required) | Whether one public original matches your SHA-256 |

Search example:

```json
{
  "query": "\"soil survey\" maps",
  "mediatype": "texts",
  "year_to": 1950,
  "limit": 5
}
```

Comparison example:

```json
{
  "identifier": "your-item-identifier",
  "expected": [
    {
      "name": "data.csv",
      "size": 1024,
      "md5": "0123456789abcdef0123456789abcdef"
    }
  ]
}
```

## Limits

- It reads and never uploads, changes or deletes anything.
- A matching listed checksum does not read the file. Use `archive_verify_file` for a byte check of a public original up to 16 MiB.
- Items with a very large file list can go over the 8 MB metadata limit. Open the item page for those.
- A listing does not show peer review or permission to reuse.

[Source documentation](https://archive.org/developers/md-read.html)

## If something goes wrong

| What you see | What to do |
| --- | --- |
| No matches | Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists. |
| “Could not be confirmed” | The ID is wrong, not public or outside this source. Check the source page. |
| “Limiting requests” | Wait for the pause to end before another lookup. |
| “Could not be verified” | The source answered in an unexpected way. Open the record there before citing it. |

## Privacy

Your search words and record IDs go straight to archive.org. The plugin keeps no search history. Checked records stay in memory for up to five minutes. Do not send private or unpublished material. [Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

This independent tool is not made or endorsed by the organizations it searches.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
