# Finder for Johns Hopkins Research Data Repository

Search Johns Hopkins Research Data Repository at Johns Hopkins University via DataCite. Check public citation metadata against that repository.

Find one record about “robot” in Johns Hopkins Research Data Repository. Check its ID and cite the source.

| Tool | Input | Result |
| --- | --- | --- |
| `johns_hopkins_research_data_search` | `query` and optional `limit` (1–3) | Source-checked matches with omitted count and warnings |
| `johns_hopkins_research_data_record` | One returned `id` | Verified citation metadata for that exact record |

Both tools are fixed to **Johns Hopkins Research Data Repository** (`gdcc.jhu`). Keep the record ID from the search. Check the returned authors and source link before citing. A missing author count leaves attribution unknown. A partial result has `omittedCount` and `warnings`. An unverifiable page returns an error.

Run locally with Python 3.12 or later using `python3 runtime.py` over MCP stdio. It needs only the standard library. John Tordoff's independent beta has no institutional endorsement. No credentials, direct downloads, saved queries or analytics. Public keywords and record IDs go to DataCite, which may log them. Verify attribution at the original source. Metadata indexes can be incomplete. Source metadata retains its own terms. Code is MIT.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
