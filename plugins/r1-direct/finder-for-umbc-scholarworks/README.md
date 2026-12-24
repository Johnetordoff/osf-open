# Finder for ScholarWorks@UMBC

Search ScholarWorks@UMBC (University of Maryland, Baltimore County) and check one exact public record. Asks the source directly. Title check pending.

> Use Finder for ScholarWorks@UMBC to search for “laser fault injection”. Check one result by its ID and cite the source.

| Tool | What it does |
| --- | --- |
| `umbc_scholarworks_search` | Search with a few specific public keywords. Up to 10 results a page. |
| `umbc_scholarworks_record` | Reads one exact record by its ID and confirms that it belongs here. |

**Title check pending:** search, exact lookup and page 2 worked on 24 December 2026, but no person has yet compared a record's title with its public page. [See the check](https://github.com/Johnetordoff/osf-open/blob/main/r1-recovery/incidents/133-umbc.md).



It runs on your computer with Python 3.12 or later and needs no account or key. Your keywords and record IDs go straight to the repository itself. If the source refuses, the tool stops asking for at least an hour. To keep that pause after a restart, it saves host names and times in a small file in your cache folder, and no searches.

[Privacy notice](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) · [Support](https://github.com/Johnetordoff/osf-open/issues) · [MIT license](LICENSE). The university does not run or endorse this plugin.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
