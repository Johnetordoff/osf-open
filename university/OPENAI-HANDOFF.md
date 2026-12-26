# Finish 13 R1 repository Finders on ChatGPT

On 23 December 2026 the hosted R1 directory listed the repository collection of 28 campuses as `pending`. These 13 now have a working server that can be ported. Each returned a public record and matched it on a separate exact lookup that day.

| Campus key | University | Package | Fixed source | Test search | Checked record |
| --- | --- | --- | --- | --- | --- |
| 013 | Carnegie Mellon University | `finder-for-carnegie-mellon-kilthub` | OpenAlex `S7407050927` | robotics | `W2110585328` |
| 022 | Drexel University | `finder-for-drexel-research-discovery` | OpenAlex `S7407064447` | health | `W4400180752` |
| 024 | East Carolina University | `finder-for-ecu-scholarship` | OpenAlex `S4306402312` | coastal | `W2990304734` |
| 042 | Lehigh University | `finder-for-lehigh-preserve` | OpenAlex `S7407055445` | bridges | `W7133060022` |
| 051 | Montana State University | `finder-for-montana-state-scholarworks` | OpenAlex `S4306402563` | snow | `W2161572469` |
| 055 | North Carolina State University | `finder-for-ncsu-repository` | OpenAlex `S4306402468` | forest | `W2132250686` |
| 057 | Northeastern University | `finder-for-northeastern-drs` | OpenAlex `S4306400714` | networks | `W2055620707` |
| 080 | Texas A&M University | `finder-for-tamu-oaktrust` | OpenAlex `S4306400291` | water | `W2081288537` |
| 081 | Texas Tech University | `finder-for-ttu-thinktech` | OpenAlex `S4306402519` | cotton | `W2036853593` |
| 132 | University of Maine | `finder-for-umaine-digitalcommons` | OpenAlex `S4306402196` | lobster | `W7209887664` |
| 039 | Johns Hopkins University | `finder-for-johns-hopkins-research-data` | DataCite `gdcc.jhu` | robot | `10.7281/t1/ep0w7y` |
| 067 | Princeton University | `finder-for-princeton-data-commons` | DataCite `pu.dataspace` | plasma | `10.34770/p8qc-vr18` |
| 171 | University of Virginia | `finder-for-uva-libradata` | DataCite `uva.libra` | climate | `10.18130/v3/va6cm8` |

Packages are in [`plugins/r1-repositories`](../plugins/r1-repositories/README.md). Each has a portable `plugin.json` and `mcp.json`, a skill and a Python 3.12 server with no dependencies. They are generated from [`r1_profiles.tsv`](r1_profiles.tsv).

## What is left

1. **Icon approval: done.** John Tordoff approved the 13 icons on 24 December 2026. All 13 are in the [OpenAI catalog](../.agents/plugins/marketplace.json).
2. **Hosting: code done, not deployed.** [`r1.mjs`](../hosted/repositories/r1.mjs) has a route for each of the 13. On 24 December 2026 all 13 passed the project's release checker (search, then exact lookup) with the site running locally. Nothing is on the live site yet. Steps are below.
3. **Release checks.** Complete the [listing](../docs/finders/RELEASE-GATE.md) and [analytics](../analytics/RELEASE_GATE.md) gates. Only then change the campus from `pending`.

## Deploy the 13 routes

The live site https://r1-repository-mcp-finders.johnetordoff.chatgpt.site is newer than `hosted/` here, so do not copy the whole folder over it. In the site's current source:

1. Add `hosted/limits.mjs` and `hosted/repositories/r1.mjs`. The tables `direct_rate`, `provider_hold` and `finder_quality` must exist, as in [`schema.sql`](../hosted/schema.sql). No key is needed.
2. Add the routes to the site's own list: `import {finders as r1} from './r1.mjs'`, then `{...finders, ...r1}`. On the home page, link to `cfg.home` for these.
3. Deploy. None of the 13 names was in use on 24 December 2026: `cmu`, `drexel`, `ecu`, `lehigh`, `montana`, `ncsu`, `neu`, `tamu`, `ttu`, `maine`, `jhu`, `princeton`, `uva`.
4. Append [`r1-cases.json`](../hosted/repositories/r1-cases.json) to `analytics/finder_cases/repositories.json`. Run the **Finder live** workflow for `repositories`. Every one must pass before its status changes.

The non-English notices were drafted with AI. A native speaker should review them.

## Before you call a campus finished

These 13 read a public index, not the repository itself. [R1 recovery](../r1-recovery/README.md) tracks tools that ask the repository directly, and does not count these as passes. List them as index Finders and leave that tracker as it is. Its holds, such as Johns Hopkins, still apply to the repositories' own sites. These routes never contact those sites. Maine's covers a repository that closed in June 2026.

## Source traps

- **Johns Hopkins:** do not use OpenAlex `S4363607694`. In a sample of 100 DOIs, 57 belonged to Duke's repository. DataCite account `gdcc.jhu` is exact.
- **UC Berkeley and UC Santa Barbara:** OpenAlex `S7407050879` and `S7407050885` are library DOI accounts for many publishers, not eScholarship or Dryad. Do not use them.
- **Princeton and Virginia:** their DataCite accounts also hold other collections. `datacite.mjs` checks the landing-page host of every record.
- **Maine:** this covers DigitalCommons@UMaine. The hosted directory now links to a newer UMaine collection page.
- **DataCite speed:** searches took between 1 and 17 seconds. Avoid `url:*host*` wildcards, which were slower.

## Still without a usable source

Baylor, Boston College, Houston, Tulane, UC Berkeley, UC San Francisco, UC Santa Barbara, UC Santa Cruz, UMBC, UMass Lowell, UT Dallas, UT Health San Antonio, UT San Antonio, UT Southwestern and Weill Cornell. No public index found so far isolates that campus's own repository. UMBC and Weill Cornell share a repository with other campuses.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
