# Finder for Montana State ScholarWorks

Search Montana State ScholarWorks at Montana State University via OpenAlex. Check public citation metadata against that repository.

Find one record about “snow” in Montana State ScholarWorks. Check its ID and cite the source.

| Tool | Input | Result |
| --- | --- | --- |
| `montana_state_scholarworks_search` | `query` and optional `limit` (1–3) | Source-checked matches with omitted count and warnings |
| `montana_state_scholarworks_record` | One returned `id` | Verified citation metadata for that exact record |

Both tools are fixed to **Montana State ScholarWorks** (`S4306402563`). Keep the record ID from the search. Check the returned authors and source link before citing. A missing author count leaves attribution unknown. A partial result has `omittedCount` and `warnings`. An unverifiable page returns an error.

Run locally with Python 3.12 or later using `python3 runtime.py` over MCP stdio. It needs only the standard library. John Tordoff's independent beta has no institutional endorsement. No credentials, direct downloads, saved queries or analytics. Public keywords and record IDs go to OpenAlex, which may log them. Verify attribution at the original source. Metadata indexes can be incomplete. Source metadata retains its own terms. OpenAlex is CC0. Code is MIT.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
