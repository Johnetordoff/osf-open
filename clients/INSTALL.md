# Install OSF Open

> **Find the record. Verify the source. Cite with care.** For example questions, exact tool references and troubleshooting, use the [Open Scholarship research plugin field guide](../docs/plugins/README.md).

## Study Ledger · public research comparison

[Try the live example](https://study-ledger-research.pages.dev/example) · [Installation guide](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/INSTALL.md) · [Source and tests](https://github.com/Johnetordoff/osf-open/tree/main/study-ledger) · [Platform documentation](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/docs/PLATFORMS.md)

Study Ledger by John Tordoff adds an independent registration and preprint check to public OSF search. It is free and read-only. Connect `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt` in ChatGPT or `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude` in Claude without authentication. Use public keywords and IDs only. Review [privacy](https://study-ledger-research.pages.dev/privacy), [terms](https://study-ledger-research.pages.dev/terms) and [support](https://study-ledger-research.pages.dev/support).

**[Get Study Ledger support](https://github.com/Johnetordoff/osf-open/issues/new?template=study-ledger.yml)** · The form creates a public GitHub issue. Keep the title prefix to receive automated troubleshooting. Omit credentials, private records and personal information.

**Direct downloads** · [ChatGPT ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-chatgpt.zip) · [Claude ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-claude.zip) · [ChatGPT and Claude checksums](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/downloads/0.3.2/SHA256SUMS) · [DeepSeek ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.zip) · [DeepSeek checksum](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.sha256)

The [Claude package](https://github.com/Johnetordoff/osf-open/tree/main/plugins/study-ledger-claude) and ChatGPT ZIP use the public server. The [DeepSeek adapter](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/DEEPSEEK.md) supports hosted and local tools. In clients that allow personal plugin imports, install the archive and review the connection. If remote servers are restricted or the import only adds skills, use the direct MCP URL above in a supported client. Directory approval is separate.

Try “Does preprint kqxy8_v1 explicitly link to registration h79ws? Cite both records and compare the dates.” A match supports a link between the records. Check the study methods and outcomes separately.

To install the five-tool version from GitHub, add the marketplace `Johnetordoff/osf-open` and choose `study-ledger@osf-open-plugins` in Claude Code or Codex. The original OSF Open packages below remain available.

## Finders · search research repositories

For Claude, [Open Scholarship Finders](../claude/open-scholarship-finders-scripts/README.md) puts all of the Finders into one plugin.

In the Claude app or on claude.ai:

1. Open **Customize > Plugins**.
2. Select **Add > Add marketplace > Add from a repository** and enter `Johnetordoff/osf-open`.
3. Open **Discover**, select Open Scholarship Finders and then **Add**.
4. For Claude chat and Cowork, allow the [sites you want to search](../claude/open-scholarship-finders-scripts/README.md) under Settings > Capabilities.

Anthropic's guide to [plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude) shows these menus.

In Claude Code:

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install open-scholarship-finders@osf-open-plugins
```

Start a new session after installing. The lookups need Python 3.10 or newer, and no account or API key. To search a single source, install its own plugin from the [list of Claude plugins](../docs/plugins/CLAUDE-EDITIONS.md) instead.

A hosted Finder for Zenodo is also in Anthropic's own plugin directory, which [paid Claude plans](https://claude.com/docs/plugins/overview#find-and-add-a-plugin) can use. Look for its name under **Customize > Plugins > Discover**, or use `/plugin directory` in Claude Code.

In Codex, each Finder is a plugin of its own. Copy its package ID from the [Codex catalog](../.agents/plugins/marketplace.json).

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add finder-for-zenodo@osf-open-plugins
```

Some Finders also open as online tools. The [product directory](https://openscholarshipframework.org/products/) links to them.

## OSF Open · public OSF records

Choose one option for the app you use. The **read-only** release searches public Open Science Framework records and returns source links. It never edits projects, registrations, preprints, permissions or files. No OSF token is needed. Keep private material, credentials and view-only links out of prompts.

## ChatGPT chat and Live

If OSF Open is already connected, start a new chat or [ChatGPT Live](https://help.openai.com/en/articles/20001274-chatgpt-voice) conversation and ask for it by name. Respond to any approval prompt on screen.

The current connected app contains the research tools and review workflow. Historical chat archives are preserved for provenance and are no longer an active installation path.

## Claude chat and Duet

Use the Study Ledger MCP URL above for the current five-tool AI integration, or use the current source marketplace with Claude Code. Research searches require a connected server or a client that can run Python with network access to api.osf.io.

## Claude Code

Install from the public repository in a recent version of Claude Code.

```sh
claude plugin install osf-open --marketplace Johnetordoff/osf-open
```

For clients with a separate marketplace step, run both commands instead.

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install osf-open@osf-open-plugins
```

The catalog uses the current reviewed source. The plugin includes the review skill and a Python 3.12 server that uses only the standard library.

## Claude Desktop and other local MCP clients

Open the [desktop extension](https://raw.githubusercontent.com/Johnetordoff/osf-open/v0.3.0/downloads/osf-open.mcpb) with Claude Desktop to add the four tools. Review the permissions before installing. This extension provides the tools alone.

For a local MCP client, use a trusted source checkout, then set the stdio command to `python3` and supply the absolute path to `server.py` as its only argument. Use Python 3.12 or newer.

## Check your install

1. Ask “Find the OSF preprint zq7gv_v1. How many people watched the videos? Show me the source.” Check the answer against [the versioned preprint](https://osf.io/preprints/psyarxiv/zq7gv_v1/). It describes 50 participants and 36 videos.
2. Ask “Who contributed to https://osf.io/ywsdm/ and what files are in its code folder?” A working live connection can return public names and filenames. It does not read file contents.

For errors, check the client’s Python and network permissions. Wait before retrying a rate-limited lookup. You can [report an issue](https://github.com/Johnetordoff/osf-open/issues) using a public sample and client version. Remove any personal, private or account information.

## GitHub marketplace for ChatGPT workspaces and Codex

A ChatGPT workspace administrator with GitHub access can [import a marketplace](https://help.openai.com/en/articles/20001504-importing-and-syncing-plugin-marketplaces-from-github) from **Admin Console → Plugins → Add → Import marketplace**. Set the repository to `https://github.com/Johnetordoff/osf-open` and leave the marketplace path blank for the repository root. Review the available plugin before enabling it. Pin a read-only commit if you want to review all subsequent releases manually.

With the Codex CLI, use an isolated test profile or the profile where you want the skills enabled.

```sh
codex plugin marketplace add Johnetordoff/osf-open
codex plugin add osf-open@osf-open-plugins
```

This marketplace includes the review skill and its Python helpers. It does not import a private ChatGPT deployment. To verify the marketplace folders from source, run `python3 scripts/openai_marketplace.py --check` and `python3 scripts/marketplace.py --check`.
