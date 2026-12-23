# R1 Research Finder for Claude

Search public research affiliated with 187 US R1 universities, compare campuses and verify citations. Free and read-only, with no account or API key.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-r1-universities@osf-open-plugins
```

In one step, with Claude Code 2.1.275 or later:

```
/plugin install finder-for-r1-universities --marketplace Johnetordoff/osf-open
```

Start a new session afterwards. For Claude chat without the plugin, add `https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp` as a custom connector without authentication. Use one connection, not both.

## Try it

- Find public research on coral reefs from Cornell. Verify the first result and cite it.
- Compare what Temple and Penn have published on opioid use.
- Which campuses match “UT”?

## Tools

| Tool | Purpose |
| --- | --- |
| `r1_campuses` | Resolve a campus name, abbreviation or ROR to its key and collection links |
| `r1_search` | Search one campus, a selection, or all 187 |
| `r1_record` | Look up one result again, verify its affiliation and prepare a translation |

## Limits

Results use DataCite creator and contributor affiliations. Records without an organization ID are missing, and a match does not prove deposit in a campus repository. Counts do not rank universities.

## Privacy

Public search terms and record IDs go to the hosted Finder and DataCite. Do not send unpublished or private material. Your assistant and the hosting provider have their own policies.

## Status

Claude source candidate for the hosted Finder 1.0.1. It does not yet have an approved icon or a measured Claude-specific route, which the [logo](../../marketing/finder-logos/README.md) and [analytics](../../analytics/RELEASE_GATE.md) release gates require. It is not an Anthropic directory listing.

[Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
