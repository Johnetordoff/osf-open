# Study Ledger distribution guide

Checked December 18, 2026. Study Ledger is an independent research workflow by John Tordoff. It uses public Open Science Framework metadata. The package and repository retain the identifier `osf-open`.

## Voice, video and tool choice

[OpenAI's December 18 announcement](https://openai.com/index/introducing-gpt-live-1-2/) describes GPT-Live-1.2 full-duplex video. [ChatGPT Live](https://help.openai.com/en/articles/20001274-chatgpt-voice) can call plugins available to the user. Voice, video and screen sharing supply context to ChatGPT. The plugin receives tool arguments such as a public title or ID. It never needs microphone, camera or screen permissions. A host can select a connected plugin for a matching question or the user can ask for it by name. [Enhanced suggestions](https://developers.openai.com/plugins/deploy/app-review) are selective and cannot be requested.

**Voice trial.** Show a public preprint page. Ask “Check this preprint against registration h79ws. Does the paper link to it? Tell me the gap in days and leave both links in chat.” Use [this version](https://osf.io/preprints/socarxiv/kqxy8_v1/). Confirm the ID if unclear. Then interrupt with “Just the dates, please.” Check that the answer cites [the registration](https://osf.io/h79ws/), preserves the preprint version and avoids claiming adherence. Try an unrelated request next. No research lookup should run. This protocol still needs real voice and mobile testing.

### OpenAI implementation references

| Work | Official references |
| --- | --- |
| Choose and build the integration | [Plugins overview](https://developers.openai.com/plugins), [MCP architecture](https://developers.openai.com/plugins/concepts/mcp-server), [tool design](https://developers.openai.com/plugins/plan/tools), [server](https://developers.openai.com/plugins/build/mcp-server) |
| Host and install | [Package format](https://developers.openai.com/plugins/build/plugins), [connect and test](https://developers.openai.com/plugins/deploy/connect-chatgpt), [Codex MCP](https://developers.openai.com/codex/mcp), [Claude plugin compatibility](https://developers.openai.com/plugins/guides/submit-claude-plugin) |
| Relevance and trust | [Discovery and metadata](https://developers.openai.com/plugins/guides/optimize-metadata), [security and privacy](https://developers.openai.com/plugins/guides/security-privacy), [plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) |
| Submit and maintain | [Submission steps and manifest examples](https://developers.openai.com/plugins/deploy/submission), [validation errors](https://developers.openai.com/plugins/deploy/submission-errors), [review](https://developers.openai.com/plugins/deploy/app-review), [publisher dashboard](https://platform.openai.com/plugins) |
| Separate custom voice client, optional | [Live guide](https://developers.openai.com/api/docs/guides/live), [model](https://developers.openai.com/api/docs/models/gpt-live-1.2), [system card](https://deploymentsafety.openai.com/gpt-live-1-2), [WebRTC](https://developers.openai.com/api/docs/guides/voice-webrtc?api=live), [delegation](https://developers.openai.com/api/docs/guides/live-delegation), [conversations](https://developers.openai.com/api/docs/guides/live-conversations), [prompting](https://developers.openai.com/api/docs/guides/live-prompting), [voice evaluations](https://developers.openai.com/cookbook/examples/audio/voice_agent_evaluation) |

A separate voice service would require its own API credentials and could incur charges. This project does not run one. The portable local package uses stdio. A public ChatGPT directory upload needs the reviewed HTTPS configuration. Keep private Site bindings out of that archive.

## Other hosts

See [installation commands](../clients/INSTALL.md). A working GitHub install, a connected account and a reviewed directory entry are three distinct milestones.

| Host | Distribution and remaining platform steps |
| --- | --- |
| Claude Code | Install this [GitHub marketplace](https://code.claude.com/docs/en/plugins/marketplace-reference) directly. Review [plugin fields](https://code.claude.com/docs/en/plugins/manifest-reference). |
| Claude and Claude Duet | [Connect a remote server](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). [Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) uses connected tools subject to user permissions. For public discovery, check [eligibility](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy) and submit via the [developer portal](https://claude.ai/directory/manage/new) on an eligible account. [Submission options](https://claude.com/resources/articles/build-plugins-for-claude) include a remote connector and a GitHub bundle. |
| DeepSeek | Use the [Harness MCP client](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md) or the [host function bridge](../clients/DEEPSEEK.md). The [Responses API](https://api-docs.deepseek.com/guides/responses_api/) currently ignores built-in MCP. [Tool calls](https://api-docs.deepseek.com/guides/tool_calls/) require client execution. No consumer directory listing is implied. |
| Gemini CLI | [Installation and discovery](https://geminicli.com/docs/extensions/releasing/) use a GitHub repository and root manifest. The gallery crawler also needs the repository topic `gemini-cli-extension`. |
| Copilot, VS Code, Cursor, Antigravity | [Copilot CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference), [VS Code](https://code.visualstudio.com/api/extension-guides/ai/mcp), [Cursor](https://cursor.com/marketplace/publish), [Antigravity](https://antigravity.google/docs/build-plugins/). Run the local configuration helper for supported clients. |
| General MCP | [Remote server schema](https://modelcontextprotocol.io/registry/remote-servers) and [registry publishing](https://modelcontextprotocol.io/registry/quickstart) require a reachable endpoint and verified publishing namespace. |

## Research source and review boundaries

- [OSF API](https://developer.osf.io/), [machine-readable API description](https://developer.osf.io/swagger.json), [API guidance](https://help.osf.io/article/377-add-ons-api-home-page), [project changes](https://help.osf.io/article/744-osf-projects-api-impact), [terms](https://osf.io/terms-of-use/). The code uses public GETs. Each research record retains its licensing and access conditions.
- OpenAI §3.5 restricts unofficial third-party connectors. Describe the evidence check honestly and verify authorization before making a directory attestation. Study Ledger checks explicit links and dates, reports missing evidence and guides comparisons with a manuscript. A shared title alone never establishes study identity.
- Anthropic §3.F covers control of connected endpoints and resources. The maintainer controls this software, while the Center for Open Science operates OSF. Resolve the applicable eligibility questions with the platform before claiming control or endorsement.
- For review, verify publisher identity, domain, support, terms, privacy, software rights and audience eligibility. Record actual host interactions, check five positive and three non-trigger cases on the saved version, and respond to portal findings. Review and publication are separate actions.
