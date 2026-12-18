# Study Ledger 0.3.2 measured-connection update

Candidate archive commit: 3f9e3a454bce7344b6df91e92a542cacad68f00c. Native compatibility tests from Dec 18, 2026 (isolated local profiles, no model calls):
- Claude Code 2.1.352: strict manifest validation and isolated local marketplace installation passed; displayed 0.3.2 enabled at the exact named route. The native validation noted missing icon and explicit privacy URL (nonblocking warnings); prior direct release archive pin is preserved.
- DeepSeek Harness 0.3.0-rc.4: loaded patch, installed local bundle and dumped config containing the measured DeepSeek route.
- Codex CLI: installed explicit URL in isolated CODEX_HOME and confirmed streamable_http via mcp get.
- Gemini CLI 0.74.1: installed and listed the new local extension 0.3.2 active with the named remote URL.
- Registry: versioned manifest checker passed; read-only lookup succeeded via signed QA endpoint. Public Registry publication requires separate OIDC workflow receipt.
- ChatGPT and generic Claude custom import packages: actual archive checks and signed live route QA passed; native import not verified, so candidates only until native workflow passes. Do not claim they were automatically installed, released to any external directory, or reviewed by that provider.
- All seven QA calls returned HTTP 200 and successful OSF searches; they did not inflate adoption. Existing shared endpoint and offline stdio packages remain compatible, not silently migrated.

The updated Claude Code and DeepSeek ZIPs may be published as the versioned release; ChatGPT/general Claude candidate ZIPs are not release assets. Existing ChatGPT app-backed OSF Open and Editor have already been connected to aggregate adoption; the newly deployed beta has separate collector integration and awaits authenticated native receipt. No additional paid services, model inference or upgrades.
