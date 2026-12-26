# Install Study Ledger

[0.3.2 native-qualified updates](https://github.com/Johnetordoff/osf-open/releases/tag/study-ledger-0.3.2) · [Historical release](https://github.com/Johnetordoff/osf-open/releases/tag/study-ledger-2026.12.18) · [Verified Claude Code, DeepSeek Harness and five live tools](https://github.com/Johnetordoff/osf-open/actions/runs/50352948174)

**Version 0.3.2:** Claude Code, DeepSeek, Codex and Gemini CLI native configuration checks passed; use the named gateway. The ChatGPT and generic Claude ZIPs are *import candidates* pending native import checks. Existing app-backed ChatGPT plugins retain their measured connections. See [verification](../releases/0.3.2/README.md).

## Connect the public server

[Try the live example](https://study-ledger-research.pages.dev/example) · [Source and tests](https://github.com/Johnetordoff/osf-open/tree/main/study-ledger) · [Platform documentation](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/docs/PLATFORMS.md)

Study Ledger by John Tordoff adds an independent registration and preprint check to public OSF search. It is free and read-only. For a new remote connection, use `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt` in [ChatGPT Plugins](https://chatgpt.com/plugins) or `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude` in [Claude](https://claude.ai/) with **no authentication**. The older shared `/mcp` endpoint still works and records aggregate calls without assigning them to a platform. See [all measured remote connections](MEASURED_REMOTE.md) and opt-in installation measurement. Existing archive links are historical releases; new compatible remote releases must follow the [analytics release gate](../../analytics/RELEASE_GATE.md). Local installs remain unobserved unless the user chooses a measured remote connection. Use public keywords and IDs only. Review [privacy](https://study-ledger-research.pages.dev/privacy), [terms](https://study-ledger-research.pages.dev/terms) and [support](https://study-ledger-research.pages.dev/support).

**[Get Study Ledger support](https://github.com/Johnetordoff/osf-open/issues/new?template=study-ledger.yml)** · The form creates a public GitHub issue. Keep the title prefix to receive automated troubleshooting. Omit credentials, private records and personal information.

If you opened the issue, you can ask for follow-up help in a comment or [by replying to a GitHub notification](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications). Reply with only one command, without a signature or quoted text. Choose `/study-ledger chatgpt`, `/study-ledger claude`, `/study-ledger deepseek`, `/study-ledger connection`, `/study-ledger search` or `/study-ledger compare`. Each command gets one automated reply per issue. Email replies become public comments.

**Direct downloads** · [ChatGPT ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-chatgpt.zip) · [Claude ZIP (0.3.2 import candidate)](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-claude.zip) · [ChatGPT and Claude checksums](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/downloads/0.3.2/SHA256SUMS) · [DeepSeek ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.zip) · [DeepSeek checksum](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.sha256)

The [Claude package](https://github.com/Johnetordoff/osf-open/tree/main/plugins/study-ledger-claude) and ChatGPT ZIP use the public server. The [DeepSeek adapter](https://github.com/Johnetordoff/osf-open/blob/main/study-ledger/clients/DEEPSEEK.md) supports hosted and local tools. In clients that allow personal plugin imports, install the archive and review the connection. If remote servers are restricted or the import only adds skills, use the direct MCP URL above in a supported client. Directory approval is separate.

Try “Does preprint kqxy8_v1 explicitly link to registration h79ws? Cite both records and compare the dates.” A match supports a link between the records. Check the study methods and outcomes separately.

To install the five-tool version from GitHub, add the marketplace `Johnetordoff/osf-open` and choose `study-ledger@osf-open-plugins` in Claude Code or Codex.


Study Ledger is an independent, read-only tool for public Open Science Framework research. Its repository is `Johnetordoff/osf-open` and its package name is `study-ledger`. The software is free under the [MIT license](../LICENSE). Your AI provider may charge separately.

## Install from GitHub

Claude Code and Codex install the plugin from this project’s marketplace. Claude Code and Gemini CLI use the public HTTPS server. The updated Codex plugin uses its platform-specific remote MCP endpoint; the original offline Python server remains available by generating a local config. For GitHub Copilot use the configuration helper below. Select **one** route per client. Review the repository and prompts before trusting local code. For local Python installations, the client starts [server.py](../server.py) over standard input and output. No OSF account, Python packages or listening port are required.

| Client | Run in a terminal |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/plugins/create-marketplace) | `claude plugin marketplace add Johnetordoff/osf-open` then `claude plugin install study-ledger@osf-open-plugins` |
| [Codex CLI](https://developers.openai.com/plugins/build/plugins) | `codex plugin marketplace add Johnetordoff/osf-open` then `codex plugin add study-ledger@osf-open-plugins` |
| [Gemini CLI](https://geminicli.com/docs/extensions/reference/) | `gemini extensions install https://github.com/Johnetordoff/osf-open` |

Start a new session. If your ChatGPT desktop app supports local marketplaces, register the repository with the Codex marketplace command, restart the app and look for **Study Ledger** in the Plugins Directory's source picker. Choose Install. This gives you a personal installation. Public directory review is separate.

## Use an existing checkout

For local clients that need a configuration file, clone the repository somewhere permanent. If you already have the repository, start with the test command in its root directory.

```sh
git clone https://github.com/Johnetordoff/osf-open.git
cd osf-open/study-ledger
python3 -m unittest discover -s tests -v
python3 clients/configure.py deepseek
```

Replace `deepseek` in the last command with a target below. The helper prints a snippet using absolute paths on the machine that will run the tool. It leaves settings unchanged. **Merge just the new entry** into your existing configuration. Keep these machine-specific paths private. Regenerate them if the repository or Python moves.

| Target | Where the snippet goes |
| --- | --- |
| `deepseek` | [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md) accepts this YAML list entry in a custom Cordis composition. For a [managed server](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-manager/README.md) in Desktop or Web settings, use name `osf-open` and copy the transport, command and single argument from `config`. Use one method. Developers using the API directly can use the [function bridge](DEEPSEEK.md). |
| `claude-desktop` | Merge into `mcpServers` in [Claude Desktop's configuration](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-local-servers), then fully quit and reopen the app. |
| `codex` | Append the [MCP table](https://developers.openai.com/codex/mcp) to `~/.codex/config.toml` if you haven't installed the plugin. |
| `vscode` or `copilot` | Merge into `mcpServers` in [Copilot's native configuration](https://code.visualstudio.com/api/extension-guides/ai/mcp), normally `~/.copilot/mcp-config.json`. The list names the current tools explicitly. Refresh it if you add tools. |
| `cursor` | Merge into `mcpServers` in [Cursor or Grok Build](https://docs.grok.com/build/agents-window/mcp) at `~/.cursor/mcp.json`. |
| `antigravity` | Merge into `mcpServers` in [Google Antigravity](https://antigravity.google/docs/mcp/) at `~/.gemini/config/mcp_config.json`. |

## Check your installation

After restarting the client, review its MCP tools. Try these prompts to check the integration.

1. Ask “Search OSF for two public registrations with coastal in the title. Cite their OSF links.” Check that `osf_search` ran and that the links point to registrations. A service error does not mean the search had zero matches.
2. Ask “Open the first registration and show the primary outcome with the source field.” Check that `osf_fetch` ran and the answer identifies missing evidence if OSF provides no outcome.
3. For a known pair, ask “Compare this registration with this versioned preprint. Flag any missing evidence.” Include both public URLs. Confirm that `osf_compare` receives the registration as `registration` and the preprint as `preprint`.

If the plugin fails to start, confirm the client can run the correct Python version. Desktop apps may use a different search path from your terminal. The snippets above supply absolute paths. To disconnect, uninstall the plugin or remove its specific configuration entry, then restart the client.

## Using a cloud assistant

Cloud assistants need a hosted server that they can reach. A local process cannot provide a cloud connection on its own. See the [ChatGPT adapter](../chatgpt/README.md). For [Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp), a trusted deployment's HTTPS MCP endpoint can be added as a custom connector. [Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) uses connected apps from the same Claude account. Test a real lookup there before relying on it. Tool selection and recommendations are up to each host.

Public searches send keywords and record IDs to OSF. The host may also send results to its model provider. Avoid private material and links containing secrets. Check the source record before drawing conclusions about a study.
