# R1 repository Finders (Claude)

Each plugin searches one university repository through its public OpenAlex source. Unlike the [campus Finders](../r1-campuses/README.md), a match here is a record listed for that repository. The plugins run on your computer with Node.js 22 or later and need no account or API key.

```text
/plugin marketplace add Johnetordoff/osf-open
/plugin install finder-for-mit-dspace@osf-open-plugins
```

| University | Repository | Plugin |
| --- | --- | --- |
| California Institute of Technology | CaltechDATA | [`finder-for-caltechdata`](finder-for-caltechdata/README.md) |
| Columbia University | Columbia Academic Commons | [`finder-for-columbia-academic-commons`](finder-for-columbia-academic-commons/README.md) |
| Harvard University | Digital Access to Scholarship at Harvard (DASH) | [`finder-for-harvard-dash`](finder-for-harvard-dash/README.md) |
| Massachusetts Institute of Technology | DSpace@MIT | [`finder-for-mit-dspace`](finder-for-mit-dspace/README.md) |
| New York University | NYU UltraViolet | [`finder-for-nyu-ultraviolet`](finder-for-nyu-ultraviolet/README.md) |
| University of Pennsylvania | ScholarlyCommons | [`finder-for-penn-scholarlycommons`](finder-for-penn-scholarlycommons/README.md) |
| Pennsylvania State University | ScholarSphere | [`finder-for-penn-state-scholarsphere`](finder-for-penn-state-scholarsphere/README.md) |
| Stanford University | Stanford Digital Repository | [`finder-for-stanford-digital-repository`](finder-for-stanford-digital-repository/README.md) |
| Temple University | TUScholarShare | [`finder-for-temple-scholarshare`](finder-for-temple-scholarshare/README.md) |

On 23 December 2026 each one returned a public record and confirmed it by exact lookup. OpenAlex coverage can be partial, and its anonymous quota is shared. These packages have no icons. Regenerate them with `python3 scripts/r1_repositories.py`, then `python3 scripts/marketplace.py`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
