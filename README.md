<img src="marketing/finder-logos/master.png" width="76" alt="">

# OSF Open

Independent research tooling for the Open Science Framework (OSF), maintained by John Tordoff. Choose a tool based on whether you need public metadata, research comparison, file workflows, or provider integrations. This public repository is **not** the official OSF service and does not itself provide the flagship research workspace. The independent Open Scholarship Framework has three product families: **Study Ledger** (flagship research organization and comparison), **Finders** (optional discovery) and **Publishers** (optional, provider-authorized publication/deposit). Finders and Publishers can be used independently or with Study Ledger projects. The former OSF Projects brand is now Study Ledger; technical identifiers and the public read-only comparison integration remain unchanged.

> **Knowledge belongs in the light.** Discover public research records, trace persistent identifiers, and follow evidence back to its source.
>
> [Research plugin field guide](docs/plugins/README.md) · [Explore the research plugin campaign](marketing/index.html) · [Campaign copy and visual identity](marketing/CAMPAIGN.md)

## Search by repository

[Run the Finder live checks](https://github.com/Johnetordoff/osf-open/actions/workflows/finder-live.yml) on demand, or run `python3 -I -B analytics/finder_smoke.py` from the checkout. Each check searches for a known public work and looks up that same record. [Choose one Finder, inspect the examples or interpret the results](analytics/finder_cases/README.md).

Each Finder is a separate local plugin. Install the one you need. In Claude, [one plugin](#install-in-claude) holds them all. The local Finders run on Python 3.12 or later with only the standard library. They read public metadata directly from the API shown below and do not require a repository account. They do not store searches or report installations. Your AI client and the API provider may retain logs. Use public identifiers and keywords only.

| Repository | Plugin in this marketplace | What it checks |
| --- | --- | --- |
| Harvard Dataverse | [Finder for Harvard Dataverse](plugins/finder-for-harvard-dataverse/README.md) | Dataset DOI, published version, file restrictions and license |
| Figshare | [Finder for Figshare](plugins/finder-for-figshare/README.md) | Public articles, versioned DOI and file metadata |
| Open Science Framework (OSF) | [OSF Open](docs/plugins/osf-open.md) | Public projects, registrations and preprints using the existing OSF tools |
| Zenodo | [Finder for Zenodo](plugins/finder-for-zenodo/README.md) | Release comparisons and APA-style, RIS and BibTeX citations |
| Dryad | [Finder for Dryad](plugins/finder-for-dryad/README.md) | Dataset DOI, authors, publication date and keywords |
| PANGAEA | [Finder for PANGAEA](plugins/finder-for-pangaea/README.md) | Title phrases and public DOI metadata indexed by DataCite |
| Mendeley Data | [Finder for Mendeley Data](plugins/finder-for-mendeley-data/README.md) | Public DOIs and dataset citations indexed by DataCite |
| University repositories | [Finder for University Repositories](plugins/finder-for-university-repositories/README.md) | Local directory, source-specific public metadata search and record checks (beta) |

[University Finder candidates](university/README.md) include separate local builds for individual repositories. Index coverage varies. Directory entries and unverified candidates do not imply a public listing or live access.

### Install in Claude

Start with [Open Scholarship Finders](claude/open-scholarship-finders-scripts/README.md). It holds all of the Finders in one plugin. In the Claude app or on claude.ai, add it [under Customize > Plugins](clients/INSTALL.md#finders--search-research-repositories). In Claude Code:

```shell
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install open-scholarship-finders@osf-open-plugins
```

To search a single source, install its own plugin instead, such as `finder-for-figshare@osf-open-plugins`. The [list of Claude plugins](docs/plugins/CLAUDE-EDITIONS.md) names them. Zenodo, Figshare, PANGAEA and Mendeley Data were tested in Claude Code against the live services on 23 December 2026.

The public [product directory](https://openscholarshipframework.org/products/) lists the Finders and shows which ones have a Claude version, a Codex version or an online tool.

### Install in Codex

Add the marketplace once. Follow the link for your plugin above to copy its installation command, or look up the exact package ID in the [Codex catalog](.agents/plugins/marketplace.json). If you already added this marketplace, refresh it in your client.

```shell
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-harvard-dataverse@osf-open-plugins
```

Other local MCP clients can launch `python3` with the full path to the chosen Finder’s `runtime.py`.

Ask “Which published version of Harvard Dataverse DOI 10.7910/DVN/TJCLKP is available? Link to the record and list its first three files.” Check the original before reusing data. No Finder downloads files or changes deposits. The independent tools in this repository have no institutional endorsement. An entry here is separate from approval in the public ChatGPT directory.

[Report a defect](https://github.com/Johnetordoff/osf-open/issues) using a public example. Omit sensitive material and credentials.

## Start here

| I want to… | Use | Documentation |
| --- | --- | --- |
| Search projects, registrations, preprints and contributors | OSF Open (read-only MCP) | [Client installation](clients/INSTALL.md) |
| Compare a registration with a preprint | Study Ledger (read-only MCP) | [Study Ledger](study-ledger/README.md) |
| Query public records from Python or the shell | Public API Kit | [Checks and examples](CHECKS.md), [anonymous client guide](PUBLIC-CLIENTS.md) |
| List, download or export OSF files; assess migration workflows | OpenOSF file client (alpha) | [OpenOSF guide and validation status](OPENOSF.md) |
| Explore external research repositories | Independent Zenodo add-on prototype | [Public metadata guide](addons/zenodo/README.md), [sandbox guide](addons/zenodo/SANDBOX.md) |
| Contribute or use an AI coding agent | Source checkout | [AGENTS.md](AGENTS.md) |

**Maturity and permissions:** the public metadata clients and the Study Ledger MCP integration in this repository are read-only. The OpenOSF file-client alpha has a separate, expressly authorized write path; live authenticated writes and OAuth are not yet qualified according to its [validation record](OPENOSF.md). The Zenodo add-on is experimental; sandbox experiments are distinct from production publishing. Do not interpret the existence of a tool, package or offline test as proof of live deployment or official endorsement.

### Quick local discovery (Python 3.12+, standard library)

```sh
git clone https://github.com/Johnetordoff/osf-open.git
cd osf-open
python3 -I -B openosf_public.py kit -h
python3 -B -m unittest discover -s tests -v
```

See [PUBLIC-CLIENTS.md](PUBLIC-CLIENTS.md) for the separate anonymous distribution, and the guides above for other workflows.

## Study Ledger · public research comparison

[Try the live example](https://study-ledger-research.pages.dev/example) · [Installation guide](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/INSTALL.md) · [Source and tests](https://github.com/Johnetordoff/osf-open/tree/main/study-ledger) · [Platform documentation](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/docs/PLATFORMS.md)

Study Ledger by John Tordoff adds an independent registration and preprint check to public OSF search. It is free and read-only. Connect `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt` in ChatGPT or `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude` in Claude without authentication. Use public keywords and IDs only. Review [privacy](https://study-ledger-research.pages.dev/privacy), [terms](https://study-ledger-research.pages.dev/terms) and [support](https://study-ledger-research.pages.dev/support).

**[Get Study Ledger support](https://github.com/Johnetordoff/osf-open/issues/new?template=study-ledger.yml)** · The form creates a public GitHub issue. Keep the title prefix to receive automated troubleshooting. Omit credentials, private records and personal information.

**Direct downloads** · [ChatGPT ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-chatgpt.zip) · [Claude ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-claude.zip) · [ChatGPT and Claude checksums](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/downloads/0.3.2/SHA256SUMS) · [DeepSeek ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.zip) · [DeepSeek checksum](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.sha256)

The [Claude package](https://github.com/Johnetordoff/osf-open/tree/main/plugins/study-ledger-claude) and ChatGPT ZIP use the public server. The [DeepSeek adapter](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/DEEPSEEK.md) supports hosted and local tools. In clients that allow personal plugin imports, install the archive and review the connection. If remote servers are restricted or the import only adds skills, use the direct MCP URL above in a supported client. Directory approval is separate.

Try “Does preprint kqxy8_v1 explicitly link to registration h79ws? Cite both records and compare the dates.” A match supports a link between the records. Check the study methods and outcomes separately.

To install the five-tool version from GitHub, add the marketplace `Johnetordoff/osf-open` and choose `study-ledger@osf-open-plugins` in Claude Code or Codex. This Study Ledger integration compares public research records; it is one component of the broader Study Ledger product. It does not include a game.

OSF Open can also search the public [Open Science Framework](https://osf.io/), check what researchers originally planned, and find the people and files behind a project. No OSF account or API key is needed.

## Usage analytics and measured connections

[Analytics and platform-specific MCP connection routes](analytics/README.md) are available as an optional, privacy-preserving measurement release. Distribution does not imply installation or individual user counts; existing connectors and local clients remain unmeasured unless explicitly connected to a supported measurement route. No paid analytics services are required.

## Install OSF Open

[Installation guide for ChatGPT, Claude, Duet and local clients](clients/INSTALL.md)

For Claude Code, install directly from this repository’s marketplace.

```sh
claude plugin install osf-open --marketplace Johnetordoff/osf-open
```

The current ChatGPT app and source marketplaces provide research tools and the review workflow only. The historical v0.3.0 release remains immutable for provenance and is no longer an active installation path. The four-tool [Claude Desktop extension](https://raw.githubusercontent.com/Johnetordoff/osf-open/v0.3.0/downloads/osf-open.mcpb) contains research tools only. For your own deployment, see the [ChatGPT adapter](https://github.com/Johnetordoff/osf-open/tree/main/chatgpt).

## Python API Kit 0.1.1

[Download the standalone kit and checksums](https://github.com/Johnetordoff/osf-open/releases/tag/api-kit-v0.1.1) or [read the guide and commands](https://github.com/Johnetordoff/osf-open/blob/main/CHECKS.md). This independent, read-only client uses Python 3.12+ and the standard library. It includes a searchable API field guide, a study overview, compact registration searches and tests for changes to the API.

Agents can use the [connection guide](https://github.com/Johnetordoff/osf-open/blob/main/api-kit/AGENTS.md) and [machine-readable plugin information](https://github.com/Johnetordoff/osf-open/blob/main/api-kit/plugin-discovery.json) to discover Study Ledger, verify download checksums and check whether a compatible host already has the five public research tools. Both files ship in the ZIP.

From the extracted kit or this repository, compare two saved observations offline or check the current public API.

```sh
python3 osf_check.py diff --current checks/repeat-3.json
python3 osf_check.py check
```

## Try these prompts

- “Open https://osf.io/ywsdm/ and list the contributors and public folders. Which files are in the code folder?”
- “Compare this registration with the manuscript I attached. Cite the registered fields and manuscript pages, and flag missing evidence.”

## Research tools

| Tool | Required inputs | Result |
| --- | --- | --- |
| `osf_search` | `kind`, `query` | Case-insensitive title matches with IDs, excerpts and source links. |
| `osf_fetch` | `kind`, `identifier` | Public metadata, available registration answers, dates, DOI and preprint links. |
| `osf_contributors` | `kind`, `identifier` | Contributor names in OSF order, profile links where available and bibliographic credit. |
| `osf_files` | `kind`, `identifier` | OSF Storage file and folder metadata. Pass a returned `folder_id` to browse a subfolder. |

Use `project`, `registration`, or `preprint` for `kind`. Supply a public OSF ID, a versioned preprint ID such as `6sbgu_v2`, or a clean OSF record link. Cite the returned preprint version.

In the current source checkout, you can also pass a search result’s `api_url` directly to `osf_fetch`, `osf_files`, or `osf_contributors`. Keep the same `kind`. For a registration, you can paste an OSF DOI such as `10.17605/OSF.IO/H79WS` or its `https://doi.org/` link. Omit credentials, query strings and fragments. Older downloads may require the record ID.

Lists accept `limit` from 1 to 10 and `page` from 1 to 1,000. Search defaults to five results and the other lists default to ten. Continue with `next_page` and keep the other arguments unchanged. `total` is OSF's count when available. `omitted` counts unavailable or skipped records on the returned page. Pages can change as OSF updates.

The [study review workflow](skills/review-study/SKILL.md) guides an assistant through comparing a registration with a preprint or a supplied manuscript. It asks for evidence on both sides and flags gaps for human review.

## Run locally

Use Python 3.12 or newer. The local server requires only the standard library. Public OSF reads require no API key or OSF login.

```sh
git clone https://github.com/Johnetordoff/osf-open.git
cd osf-open
python3 -m unittest discover -s tests -v
```

A compatible plugin host can load [plugin.json](plugin.json) and [mcp.json](mcp.json). For a standalone stdio MCP client, use `python3` with the absolute path to `server.py` as its argument. To exercise discovery and a live call from a shell, run

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 server.py
printf '%s\n' '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"osf_files","arguments":{"kind":"project","identifier":"ywsdm","limit":3}}}' | python3 server.py
```

For local HTTP clients, run `python3 server.py --http --port 8765` and send a JSON POST to `http://127.0.0.1:8765/mcp`. The development listener is loopback-only and rejects browser origins and nonlocal Host headers. Keep it local. For ChatGPT, see the [hosted adapter](https://github.com/Johnetordoff/osf-open/tree/main/chatgpt) or the [OpenAI connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt).

## Use the Python API client

```python
from osf_api import contributors, fetch, files, search

page = search("registration", "coastal", limit=3)
for hit in page["results"]:
    record = fetch(hit["kind"], hit["id"])
    print(record.get("title", record["id"]), record["url"])
    print(record.get("registration_responses", {}))

print(contributors("project", "https://osf.io/ywsdm/")["results"])
print(files("project", "ywsdm")["results"])
```

## Verify a build

Use Python 3.12 and Node.js 24 in a source checkout. No package install is required for the offline tests. They cover the OSF client, both transports, denied inputs, error recovery, privacy, archive contents, checksums, reproducible builds and launching the actual packaged entry points from a separate folder.

```sh
python3 -m unittest discover -s tests -v
node --test chatgpt/worker.test.mjs
python3 scripts/package.py --release
(cd dist && sha256sum -c SHA256SUMS)
```

For a live test of a **trusted** archive, install the [Python MCP client](https://github.com/modelcontextprotocol/python-sdk) in a temporary environment. This runs the package's declared executable. It makes public requests to OSF, reads two search pages, follows a public registration, lists contributors and checks a nested project folder. The live test depends on OSF availability and the current contents of public records.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'mcp>=1.29,<2'
.venv/bin/python scripts/check_live.py dist/osf-open.zip
.venv/bin/python scripts/check_live.py dist/osf-open-claude.zip
.venv/bin/python scripts/check_live.py dist/osf-open.mcpb
```

## OSF API and evidence limits

The [OSF developer documentation](https://developer.osf.io/) and [machine-readable API reference](https://developer.osf.io/swagger.json) describe the JSON:API resources. The client uses HTTPS GET requests under `https://api.osf.io/v2/`. The collection is `nodes` for projects, `registrations` for registrations, and `preprints` for preprints.

| Operation | OSF path and parameters |
| --- | --- |
| Title search | `/{collection}/` with `filter[title][icontains]`, `page[size]` and optional `page` |
| Read record | `/{collection}/{id}/` |
| Contributors | `/{collection}/{id}/contributors/` with `embed=users` |
| Storage | `/{collection}/{id}/files/osfstorage/` or `/{collection}/{id}/files/osfstorage/{folder_id}/` |

- OSF receives search terms and record or folder IDs. Keep private text, credentials and view-only links out of queries. Both adapters build requests from validated inputs and fixed OSF routes. They do not follow redirects or returned URLs.
- The code does not persist records, log queries, upload content or change OSF data. Hosts and OSF may have their own logging policies.
- Withdrawn records can be stubs. The tools verify the public parent and resolve the preprint version before listing files or contributors. File listings cover OSF Storage only. They do not read file contents.
- The `truncated` flag indicates excerpts or skipped fields. Registration answers are limited to 2,000 characters each and a combined budget of 16,000 characters. Structured attachments are omitted. An abstract cannot establish that a study followed its full plan.

The [MIT license](LICENSE) covers this software. Source records retain their own terms. This project is independent of OpenAI and Anthropic.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
