# Finder for R1 Universities (Claude)

Search public DataCite records linked to the 187 universities on the 2025 Carnegie R1 roster, or to named campuses, then verify the original citation. This is the Claude package of the hosted [R1 University Finder](https://r1-research-finder.johnetordoff.chatgpt.site/). It connects to the same read-only server and bundles the same two skills. No account or API key is needed.

```text
/plugin marketplace add Johnetordoff/osf-open
/plugin install finder-for-r1-universities@osf-open-plugins
```

| Tool | Use |
| --- | --- |
| `r1_campuses` | Resolve a university name, abbreviation or ROR to its three-digit campus key |
| `r1_search` | Search a public topic across all 187 campuses or a selection |
| `r1_record` | Verify one exact result and optionally prepare a translation |

Try: “Compare climate datasets linked to MIT and Stanford, and verify the first DOI.”

## Limits

- A match means that a creator or contributor has that university's ROR in DataCite. It does not establish a campus repository deposit, peer review or full-text access. Records without identifiers can be missing.
- Queries go to the hosted Finder and DataCite. Send public topics only. Metadata is read-only.
- If a response reports a cooldown, wait for `retryAt`. Do not retry automatically.
- The single-collection R1 servers, such as Cornell Law or Penn ScholarlyCommons, are not packaged here. They share a small hourly request budget.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
