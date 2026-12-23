# Finder for R1 Universities (Claude)

Search public research affiliated with 187 R1 universities, compare campuses and check a citation at its source. This package connects Claude to the existing hosted R1 Finder. It needs no local runtime, account or API key.

## Install

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-r1-universities@osf-open-plugins
```

Start a new session and approve the connection if prompted. In a Claude app that accepts custom connectors, you can instead add `https://r1-research-finder.johnetordoff.chatgpt.site/all/mcp` without authentication. Use one connection or the other.

## Try it

- Find public Temple University records about autonomous agent reliability. Verify and cite the first one.
- Compare Arizona State and Temple records on climate. Which campuses were actually queried?
- Where is American University’s research repository?

## Tools

| Tool | Use |
| --- | --- |
| `r1_campuses` | Resolve a campus name, abbreviation or ROR and get its collection link |
| `r1_search` | Search one campus, a selection or all 187 |
| `r1_record` | Recheck one returned ID and its affiliation, with optional translation input |

## Limits

Search covers DataCite records that carry a campus ROR for a creator or contributor. Affiliation does not prove a deposit in the campus repository. Works without organization IDs are missing. The single-repository R1 Finders are not included in this package.

## Privacy

Search terms and record IDs go to the hosted Finder and to DataCite. The hosted service, DataCite and your assistant have separate policies. Send public topics only. This package sends no installation identifier. [Privacy](https://r1-research-finder.johnetordoff.chatgpt.site/privacy) · [Support](https://r1-research-finder.johnetordoff.chatgpt.site/support) · [Finder terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md)

Free MIT software by John Tordoff. No university endorsement implied.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
