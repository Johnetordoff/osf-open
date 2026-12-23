# Finder for Johns Hopkins Research Data Repository

Search Johns Hopkins Research Data Repository at Johns Hopkins University via OpenAlex. Check public citation metadata against that repository.

Find one record about “data” in Johns Hopkins Research Data Repository. Check its ID and cite the source.

| Tool | Input | Result |
| --- | --- | --- |
| `jhu_research_data_search` | `query` and optional `limit` (1–3) | Source-checked matches with omitted count and warnings |
| `jhu_research_data_record` | One returned `id` | Verified citation metadata for that exact record |

Both tools are fixed to **Johns Hopkins Research Data Repository** (`S4363607694`). Keep the record ID from the search. Check the returned authors and source link before citing. A missing author count leaves attribution unknown. A partial result has `omittedCount` and `warnings`. An unverifiable page returns an error.

Run locally with Node.js 22 or later using `node scripts/server.mjs` over MCP stdio. John Tordoff's independent beta has no institutional endorsement. No credentials, direct downloads, saved queries or analytics. Public keywords and record IDs go to OpenAlex, which may log them. Verify attribution at the original source. Metadata indexes can be incomplete. Source metadata retains its own terms. OpenAlex is CC0. Code is MIT.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
