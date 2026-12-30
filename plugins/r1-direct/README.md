# Direct R1 Finders

These ask the university's own repository or library catalog, never an index of it. They run on your computer with Python 3.12 or later and need no account or key.

```text
/plugin marketplace add Johnetordoff/osf-open
/plugin install finder-for-umbc-scholarworks@osf-open-plugins
```

For Claude, [Open Scholarship Finders](../../claude/open-scholarship-finders-scripts/README.md) also has all seven.

| University | Source | Plugin |
| --- | --- | --- |
| UT Dallas | UT Dallas Theses and Dissertations | [Finder for UT Dallas Theses](finder-for-ut-dallas-theses/README.md) |
| Tulane University | Tulane Theses and Dissertations Archive | [Finder for Tulane Theses](finder-for-tulane-theses/README.md) |
| UC Berkeley | eScholarship, UC Berkeley | [Finder for UC Berkeley eScholarship](finder-for-uc-berkeley-escholarship/README.md) |
| UC San Francisco | eScholarship, UC San Francisco | [Finder for UCSF eScholarship](finder-for-ucsf-escholarship/README.md) |
| UC Santa Barbara | eScholarship, UC Santa Barbara | [Finder for UC Santa Barbara eScholarship](finder-for-uc-santa-barbara-escholarship/README.md) |
| UC Santa Cruz | eScholarship, UC Santa Cruz | [Finder for UC Santa Cruz eScholarship](finder-for-uc-santa-cruz-escholarship/README.md) |
| University of Maryland, Baltimore County | ScholarWorks@UMBC | [Finder for ScholarWorks@UMBC](finder-for-umbc-scholarworks/README.md) |

**Checked on 24 December 2026.** Search, exact lookup and page 2 worked for all seven. A program could not read the public pages, so John Tordoff opened one for each and confirmed its title. He accepted that check, so [R1 recovery](../../r1-recovery/README.md) counts all seven as passed, with their limits.

The packages also hold a `plugin.json` and `mcp.json` for Codex. John Tordoff approved their icons on 24 December 2026, so they are in the [OpenAI catalog](../../.agents/plugins/marketplace.json).

Do not edit the packages. Change `r1-recovery/` or `scripts/r1_direct.py`, then run `python3 scripts/r1_direct.py`, `python3 scripts/claude_bundle.py`, `python3 scripts/marketplace.py` and `python3 scripts/claude_icons.py`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
