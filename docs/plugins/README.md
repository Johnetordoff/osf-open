<img src="../../assets/icon.png" width="76" alt="">

# Open Scholarship · Research plugin field guide

> **Knowledge belongs in the light.** Find the public record. Verify the source. Cite with care.

Independent, repository-specific AI research tools maintained by John Tordoff. Start with the repository that holds the research, rather than assuming every search engine covers every dataset.

[Plugin campaign](../../marketing/index.html) · [Project source](../../README.md) · [Support](https://github.com/Johnetordoff/osf-open/issues)

## Find the right tool

| Repository | Best for | Field guide |
| --- | --- | --- |
| Open Science Framework (OSF) | Projects, preprints and registered study plans | [OSF Open](osf-open.md) |
| Zenodo | Version-specific citations and release comparisons | [Finder for Zenodo](../../plugins/finder-for-zenodo/README.md) |
| Harvard Dataverse | Published datasets, licenses and restrictions | [Finder for Harvard Dataverse](../../plugins/finder-for-harvard-dataverse/README.md) |
| Figshare | Article identifiers, versions and file metadata | [Finder for Figshare](../../plugins/finder-for-figshare/README.md) |
| Dryad | Dataset metadata, publication dates and reuse information | [Finder for Dryad](../../plugins/finder-for-dryad/README.md) |
| PANGAEA | Earth science dataset title phrases and DOI records in DataCite | [Finder for PANGAEA](../../plugins/finder-for-pangaea/README.md) |
| Mendeley Data | DataCite-indexed dataset citations and versioned DOI lookup | [Finder for Mendeley Data](../../plugins/finder-for-mendeley-data/README.md) |
| University repositories | Finding the public repository of a university | [Finder for University Repositories](../../plugins/finder-for-university-repositories/README.md) |
| 187 R1 universities | DataCite records by university affiliation, across all campuses or a selection (hosted server, Claude package) | [Finder for R1 Universities](../../plugins/r1-universities/README.md) |
| One R1 university | DataCite records for a single campus, with one Claude plugin per university | [R1 Campus Finders](../../plugins/r1-campuses/README.md) |
| 22 R1 repositories | Records listed for one repository, such as DSpace@MIT, through OpenAlex or DataCite (local, Claude packages, 13 of them also for Codex) | [R1 Repository Finders](../../plugins/r1-repositories/README.md) |
| 7 R1 repositories, direct | Records asked from the university's own repository or library catalog, such as ScholarWorks@UMBC (local, Claude and Codex packages) | [Direct R1 Finders](../../plugins/r1-direct/README.md) |

Each source has different coverage and metadata fields. PANGAEA and Mendeley Data use public DataCite DOI metadata, not their entire repository filesystem. None of these plugins edits a source repository.

## Connect your tools

[Local agent configuration candidates and verification guide](AGENT-INTEGRATIONS.md): Claude Desktop, Cursor, Cline, Copilot CLI, VS Code, DeepSeek Harness, OpenCode and Continue. Native client tests remain separate.

| Where you work | How to use the catalog |
| --- | --- |
| ChatGPT | If the exact plugin is already connected, start a new chat and ask for it by name. Check the source link in the answer. |
| ChatGPT workspace | Follow the existing [GitHub marketplace guide](../../clients/INSTALL.md#github-marketplace-for-chatgpt-workspaces-and-codex) with your workspace administrator. Source marketplace import and hosted app approval are separate. |
| Codex | Add the source marketplace once, then install the plugin by its exact identifier. Each repository guide includes a command. |
| Claude chat and Cowork | Under **Customize > Plugins**, add the marketplace `Johnetordoff/osf-open`, then add a plugin under **Discover** ([steps](../../clients/INSTALL.md#finders--search-research-repositories)). A hosted Finder for Zenodo is also in Anthropic's own directory there. |
| Claude Code | Add the same source marketplace and install a plugin by its package ID, as shown below. The marketplace had ten plugins on 2026-12-22. All ten installed in Claude Code 2.1.356 that day, and the seven Finders and OSF Open connected. Live provider lookups and the hosted Study Ledger connection were not checked in that run. On 2026-12-27, Open Scholarship Finders 0.3.6 installed from this GitHub marketplace in Claude Code 2.1.358. |
| Other local MCP clients | Use a trusted checkout and configure the local server command from the relevant guide. The Finders and the OSF Open server require Python 3.12 or newer and use only its standard library. |

Example for Codex:

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-zenodo@osf-open-plugins
```

Example for Claude Code:

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install finder-for-zenodo@osf-open-plugins
```

To install another plugin, choose its title in the table above and follow the installation instructions in its guide. Copy the exact package ID from the [Codex catalog](../../.agents/plugins/marketplace.json) or [Claude catalog](../../.claude-plugin/marketplace.json).

For Claude, [Open Scholarship Finders](../../claude/open-scholarship-finders-scripts/README.md) puts all 351 single plugins into one: `claude plugin install open-scholarship-finders@osf-open-plugins`. A second [edition without scripts](../../plugins/open-scholarship-finders/README.md) is prepared for Anthropic's plugin directory and is not in this marketplace.

The [Claude edition list](CLAUDE-EDITIONS.md) names the other single plugins, including preprint servers, city and state open data, European universities, repositories from Oxford to Cape Town, science agencies, retraction and replication checks, U.S. court sources and paper translation.

A source listing or available package is **not** proof of public ChatGPT directory approval, individual installation, or live endpoint health.

### Choose a language

The local Finders that run on Python explain errors and warnings in Arabic, Chinese, English, French, Russian and Spanish. Ask your assistant for the language you want, or set it for good with the environment variable `OPEN_SCHOLARSHIP_LANGUAGE` (`ar`, `zh`, `en`, `fr`, `ru` or `es`). A request that names another language still wins. Titles, names, identifiers and links always stay as the repository published them, and the search words can be in any language.

This covers the shared repository Finders, including Zenodo and the Internet Archive, the university repository Finders, the 187 R1 packages, the science data Finders and the ones for Yale Dataverse, UCLA Dataverse and Northwestern Prism. The 7 direct R1 Finders translate shared errors, but their notes about one repository’s search are still in English. The translations were drafted with AI and have not been reviewed by native speakers. [Tell us about a mistake](https://github.com/Johnetordoff/osf-open/issues).

## From a search result to a citation

The six Finder 1.1 candidates support the following workflows. Check your connected app’s tool list for availability. [See the test results and release limits](WORKFLOW-COVERAGE.md).

| What you need | What to ask for |
| --- | --- |
| A record you can verify | “Find three public datasets. Show the version, DOI, source link and any results you skipped.” |
| A second page | “Keep the query and page size. Show the next page and tell me if the total is unknown.” |
| A release comparison | “Compare these two identifiers. Check author order, version, reported license and access. Keep unknown fields visible.” |
| A citation to import | “Export this exact release as RIS for my reference manager, or BibTeX for my paper. Flag any incomplete author list.” |
| A proposed correction | “Preview the revised title beside the source. Show only the changes, then give me the draft citation without my notes.” |
| A fresh check | “Refresh the exact record and tell me when the repository was checked.” |

### Local editing and faster research workflows

A draft keeps the original record separate from suggested changes. Each call starts from the source. Omit one change to undo it, or pass `changes: {}` to reset. Draft exports carry an unverified label. Check attribution and the exact version before importing. OSF Open supports a separate citation audit through its review skill.

The Finders can reuse public records for up to five minutes in memory. Use `refresh: true` for current metadata. Searches and changes are never cached. Provider cooldowns apply even to stored records.

## A reproducible research habit

1. **Discover:** choose a repository and search with a focused public query.
2. **Inspect:** take the exact DOI, record ID or version from a result and inspect it.
3. **Check:** confirm the authors, publication date, version, reported license, accessible files and limitations. If a field is missing, mark it unknown.
4. **Cite:** record title, creators, date, version, DOI or source link and date checked. Distinguish claims supported by metadata from claims that require reading the study or analysing its data.

Example evidence note for a research notebook (illustrative template, not a live result):

| Field | What to record |
| --- | --- |
| Source | Repository and metadata API/index |
| Record | Exact title and DOI or identifier |
| Version | Reported version or “not supplied” |
| Date | Publication date and date checked |
| Reuse | Reported license and restrictions; original source checked separately |
| Evidence gap | Missing fields, inaccessible files, truncated lists or incomplete index coverage |

## Troubleshooting

| What happened | What to do |
| --- | --- |
| No match | Use a shorter public query or an exact identifier. No match is not proof that a record does not exist. |
| Wrong version | Preserve a version suffix or exact ID; confirm the reported version against the source. |
| Access denied or private record | Stop; do not supply tokens or attempt to bypass controls. |
| Rate limited | Stop and respect the provider's cooldown or Retry-After guidance before retrying. |
| Missing license, file list or citation fields | Mark them unknown and check the original record; do not guess. |
| Connection or install error | Verify the selected client, runtime and network permissions. Report a sanitized public example and client version using [GitHub Issues](https://github.com/Johnetordoff/osf-open/issues). |

## Privacy and attribution

The local tools query only public metadata and do not persist search histories themselves. The AI host and provider may retain logs. Keep unpublished content, account credentials, private links and personal information out of tool inputs and support issues. These independent tools have no institutional affiliation or endorsement. The [MIT software license](../../LICENSE) does not grant rights to repository content.

For operators, see the [release analytics gate](../../analytics/RELEASE_GATE.md) and [ChatGPT OSF adapter guide](../../chatgpt/README.md). This handbook documents source workflows, not a new release or live qualification.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
