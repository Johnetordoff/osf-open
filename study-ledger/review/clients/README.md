# Review companion builds

The seven candidates connect to Study Ledger 0.3.2. The bundled review skill links the existing five public tools to the [review workspace](https://study-ledger-research.pages.dev/review). Each archive also contains the standalone review CLI, synthetic examples, MIT license and privacy guidance. Generated files use the framework's verified owl. Presentation in a third-party catalog requires a separate check.

From the repository root, use Python 3.12 and Node.js 24.

```sh
python3 -B study-ledger/review/clients/test_build.py
python3 -B study-ledger/review/clients/build.py --out ./review-build
(cd review-build && sha256sum -c SHA256SUMS)
```

Use an empty output directory. The builder packages an explicit list of files, verifies the actual runtime configuration in every ZIP against the analytics gate, and preserves existing releases. Tests rebuild twice and run the CLI on two synthetic cases from each ZIP in HTML and JSON modes.

| Host | Configuration read from ZIP |
| --- | --- |
| Gemini CLI | gemini-extension.json |
| Google Antigravity | mcp_config.json |
| Claude Code | .mcp.json |
| Claude | .mcp.json |
| Codex | mcp.json |
| ChatGPT | mcp.json |
| DeepSeek Harness | harness/cordis.patch.yml |

## Release checks

For each client, extract the candidate into a clean location. Read its README and install the candidate in an isolated client profile. For Codex and Claude Code, register a local marketplace pointing to the extracted folder for QA. Verify the installed skill, runtime bytes and expected client route. Check discovery and a public lookup on that route. The packaged walkthrough includes a cited comparison and expected result. Verify the public host and QA accounting against the [release gate](../../../analytics/RELEASE_GATE.md) before external release. A native install, anonymous transport check or public repository alone cannot establish marketplace approval or adoption.

The Google candidates use distinct host schemas, as documented in [Antigravity's MCP guide](https://antigravity.google/docs/mcp/) and [Gemini CLI extensions](https://geminicli.com/docs/extensions/). Generic Claude and ChatGPT imports require independent host tests. The DeepSeek overlay connects the MCP server. Its host can use the included skill manually.
