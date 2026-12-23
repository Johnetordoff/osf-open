# R1 repository Finders (Claude)

Each plugin searches one university repository through its public OpenAlex source, or through DataCite for Johns Hopkins, Princeton and Virginia. Unlike the [campus Finders](../r1-campuses/README.md), a match here is a record listed for that repository. The plugins run on your computer with Python 3.12 or later, using only the standard library, and need no account or API key.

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
| Carnegie Mellon University | KiltHub | [`finder-for-carnegie-mellon-kilthub`](finder-for-carnegie-mellon-kilthub/README.md) |
| Drexel University | Drexel Research Discovery | [`finder-for-drexel-research-discovery`](finder-for-drexel-research-discovery/README.md) |
| East Carolina University | The ScholarShip | [`finder-for-ecu-scholarship`](finder-for-ecu-scholarship/README.md) |
| Lehigh University | Lehigh Preserve | [`finder-for-lehigh-preserve`](finder-for-lehigh-preserve/README.md) |
| Montana State University | Montana State ScholarWorks | [`finder-for-montana-state-scholarworks`](finder-for-montana-state-scholarworks/README.md) |
| North Carolina State University | NC State Repository | [`finder-for-ncsu-repository`](finder-for-ncsu-repository/README.md) |
| Northeastern University | Digital Repository Service | [`finder-for-northeastern-drs`](finder-for-northeastern-drs/README.md) |
| Texas A&M University | OAKTrust | [`finder-for-tamu-oaktrust`](finder-for-tamu-oaktrust/README.md) |
| Texas Tech University | ThinkTech | [`finder-for-ttu-thinktech`](finder-for-ttu-thinktech/README.md) |
| University of Maine | DigitalCommons@UMaine | [`finder-for-umaine-digitalcommons`](finder-for-umaine-digitalcommons/README.md) |
| Johns Hopkins University | Johns Hopkins Research Data Repository | [`finder-for-johns-hopkins-research-data`](finder-for-johns-hopkins-research-data/README.md) |
| Princeton University | Princeton Data Commons | [`finder-for-princeton-data-commons`](finder-for-princeton-data-commons/README.md) |
| University of Virginia | LibraData | [`finder-for-uva-libradata`](finder-for-uva-libradata/README.md) |

On 23 December 2026 each one returned a public record and confirmed it by exact lookup. OpenAlex coverage can be partial, and its anonymous quota is shared. The last 13 also include a portable `mcp.json` for ChatGPT and Codex. See the [OpenAI handoff](../../university/OPENAI-HANDOFF.md). Regenerate the packages with `python3 scripts/r1_repositories.py`, `python3 scripts/marketplace.py` and `python3 scripts/claude_icons.py`.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
