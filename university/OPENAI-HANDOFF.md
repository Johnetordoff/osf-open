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

Packages are in [`plugins/r1-repositories`](../plugins/r1-repositories/README.md). Each has a portable `plugin.json` and `mcp.json`, a skill and a Node.js 22 server with no dependencies. They are generated from [`r1_profiles.tsv`](r1_profiles.tsv).

## What is left

1. **Icon approval.** The proposed icons are in [`marketing/finder-logos/svg`](../marketing/finder-logos/svg). John Tordoff approves them under the [logo standard](../marketing/finder-logos/README.md). Add the approved PNGs and hashes there, then run `python3 scripts/r1_repositories.py` and `python3 scripts/openai_marketplace.py`. The second command lists only approved Finders, so none of the 13 is in the OpenAI catalog yet.
2. **Hosting.** The packaged servers run on the user's computer, which suits Codex. ChatGPT on the web and mobile needs a hosted HTTPS MCP route. Reuse `indexed()` in `indexes.mjs` or `datacite()` in `datacite.mjs`, with the row's fixed source. Keep the two tools read-only and the `transport()` host limits.
3. **Release checks.** Complete the [listing](../docs/finders/RELEASE-GATE.md) and [analytics](../analytics/RELEASE_GATE.md) gates, then change the campus from `pending` to `hosted`.

## Source traps

- **Johns Hopkins:** do not use OpenAlex `S4363607694`. In a sample of 100 DOIs, 57 belonged to Duke's repository. DataCite account `gdcc.jhu` is exact.
- **UC Berkeley and UC Santa Barbara:** OpenAlex `S7407050879` and `S7407050885` are library DOI accounts for many publishers, not eScholarship or Dryad. Do not use them.
- **Princeton and Virginia:** their DataCite accounts also hold other collections. `datacite.mjs` checks the landing-page host of every record.
- **Maine:** this covers DigitalCommons@UMaine. The hosted directory now links to a newer UMaine collection page, Specto. A separate Specto candidate is described below.
- **Lehigh:** `S7407055445` is the canonical ID, recorded in [`identifiers.json`](identifiers.json). Two OpenAIRE IDs describe the same repository and stay separate: `opendoar____::a8166da05c5a094f7dc03724b41886e5` has the old address `preserve.lib.lehigh.edu`, and `fairsharing_::204904e461002b28511d5880e1c36a0f` has the current one. Islandora 7 IDs such as `preserve:root` or `islandora:root` belong to the old site. Do not use them as source IDs, record IDs or filters. Lehigh results also return `repositoryUrl`, a page on `preserve.lehigh.edu`, when OpenAlex supplies one. That field has offline tests only.
- **DataCite speed:** searches took between 1 and 17 seconds. Avoid `url:*host*` wildcards, which were slower.

## Still without a usable source

Baylor, Boston College, Houston, Tulane, UC Berkeley, UC San Francisco, UC Santa Barbara, UC Santa Cruz, UMBC, UMass Lowell, UT Dallas, UT Health San Antonio, UT San Antonio, UT Southwestern and Weill Cornell. No public index found so far isolates that campus's own repository. UMBC and Weill Cornell share a repository with other campuses.

Four direct candidates cover East Carolina, Boston College, Maine and Tulane. They have offline tests, no live check, and are not ready to publish. See [Unqualified candidates](../institutional-finders/README.md#unqualified-candidates).

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
