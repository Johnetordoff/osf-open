# Finder for UT Dallas Theses

Search UT Dallas Theses and Dissertations (UT Dallas) and check one exact public record. Asks the source directly. Title check pending.

> Use Finder for UT Dallas Theses to search for “speaker recognition”. Check one result by its ID and cite the source.

| Tool | What it does |
| --- | --- |
| `utdallas_theses_direct_search` | Search with a few specific public keywords. Up to 10 results a page. |
| `utdallas_theses_direct_record` | Reads one exact record by its ID and confirms that it belongs here. |

**Title check pending:** search, exact lookup and page 2 worked on 24 December 2026, but no person has yet compared a record's title with its public page. [See the check](https://github.com/Johnetordoff/osf-open/blob/main/r1-recovery/incidents/089-ut-dallas.md).

This covers the library's collection "UT Dallas Theses and Dissertations". Theses from before December 2020 may be missing. Some later ones, such as an honors thesis of 2025, are not in it either. Nor are the other collections of the Digital Repository.

It runs on your computer with Python 3.12 or later and needs no account or key. Your keywords and record IDs go straight to the university library's own catalog. If the source refuses, the tool stops asking for at least an hour. To keep that pause after a restart, it saves host names and times in a small file in your cache folder, and no searches.

[Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE). The university does not run or endorse this plugin.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
