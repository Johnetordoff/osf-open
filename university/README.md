# University Repository Finders

This local beta includes a searchable [directory](../plugins/finder-for-university-repositories/README.md) and [29 individual Finder profiles](profiles.tsv). A profile fixes one repository and never lets the caller substitute a host. The generator creates independent, self-contained plugins with portable and Claude manifests from the same MCP implementation. Shared artwork comes from the Open Scholarship reading-room set. No university crest or affiliation.

## Build and verify

From the project root with Python 3.12 and Node 24, select a **new** output directory.

```sh
python3 -B university/build.py --output dist/universities
python3 -B university/build.py --output dist/selected --source S4306402624 --source S4306400425
node --test university/*.test.mjs
python3 -B university/check.py
node plugins/finder-for-university-repositories/scripts/server.mjs
```

The first command produces two local marketplace catalogs and all individual packages. The second builds only Temple and MIT. Run a selected package with `node dist/selected/plugins/finder-for-mit-dspace/scripts/server.mjs` in a stdio MCP client. The directory supports name search, a country filter, exact ID lookup and local package names. For example, `finder-for-mit-dspace` resolves to `S4306400425`. Use the `localFinder` field to match a listed source to its local build. For example, send these requests one per line.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"find_repositories","arguments":{"query":"Temple University","country":"US"}}}
```

Search the selected source with public keywords. Check one returned ID against the same source. Do not infer findings or redistribution rights from index metadata. The directory and standalone packages deliberately use local Node.js. A private account save does not provision remote execution for mobile.

## Evidence on December 20, 2026

| Check | Result |
| --- | --- |
| Registry imports | 7,526 OpenAlex and 7,450 OpenAIRE identifiers. Of these, 7,960 linked to at least one ROR education organization, spanning 3,883 distinct education IDs. |
| Enrichment | 86 university-associated Dataverse listings and 533 DSpace entries reviewed. A single exact website match can enrich a row. Shared or ambiguous URLs stay distinct. The resulting directory contains 15,341 source entries with 8,373 likely education matches. Neither number counts unique universities. |
| Offline | All 29 profiles and the directory started, exposed the expected read-only tools and recovered on simulated citations. Each process made exactly two fixture requests, one search and one lookup. Sensitive inputs and unknown sources made none. The directory resolved every profile by package name and source ID. Fourteen Node tests cover the three metadata routes, source identity, restrictions, partial results, missing authors and cooldowns. |
| Actual local stdio → OpenAlex | DSpace@MIT, Temple TUScholarShare, NYU UltraViolet and Columbia Academic Commons each returned a search hit and the same ID, title and link on a separate lookup. |
| Incomplete | UVA LibraData was unavailable. The other 24 profiles await live checks. Anonymous OpenAlex quota is shared. OpenAIRE returned HTTP 429, so its live route remains unverified. No retries or alternate identities. |
| Distribution | Source candidates only. Native clients, platform-specific analytics and public directory review remain separate requirements. |

### Refresh and qualify

Reproduce the inventory from source data with the commands below. The first command needs available public quota. Existing cache entries are reused. The OpenAIRE and ROR snapshots are pinned, while the OpenAlex pages may change. Select a fresh cache for a new snapshot. No campus URLs are crawled.

```sh
python3 -B university/build_registry.py --cache dist/registry --per-source --download --output dist/sources.csv
python3 -B university/index.py dist/sources.csv
python3 -B university/check.py
```

[`identifiers.json`](identifiers.json) records reviewed decisions where several index IDs describe one repository. It names the canonical ID and lists the alternates, which stay in the directory as separate IDs. Run `python3 -B university/index.py` with no input to reapply it to the current directory.

Review changes to source IDs, organization associations, policies and aliases before adding profiles. One registry ID can describe only a subset of a repository. A name, home page or author affiliation alone never qualifies a work. Cross-index duplicates are retained as different source IDs. The UVA adapter uses the fixed key `uva`. Supplements use platform, name, institution, country code, HTTPS website and evidence URL, in that order. ROR education is an estimate that includes institutions other than universities. Research data can have more than one institutional provider.

Keep published packages and existing Finder names intact. Harvard Dataverse retains its own Finder. Peking's data portal and VCU Scholars Compass remain directory-only. Japan uses indirect OpenAlex access. No private records or automated repository writes. Respect shared quotas and [release checks](../analytics/RELEASE_GATE.md). Future profiles need authority and terms checks, exact IDs, one bounded search and lookup, negative and recovery coverage, verified native execution and a separate release decision.

See the [directory credits and license links](../plugins/finder-for-university-repositories/README.md#coverage-and-attribution) for the registry sources.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
