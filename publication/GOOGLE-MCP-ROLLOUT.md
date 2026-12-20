# MCP Registry and Google distribution — staging checkpoint

On December 20, 2026 the official Registry returned two active latest records:
`io.github.Johnetordoff/osf-open` 0.3.0 and
`io.github.Johnetordoff/study-ledger` 0.3.2. The Study Ledger public status JSON
reported five passing tool checks at 13:17:42 UTC. Separately, HTTP initialize
and tools/list passed on the registry, gemini-cli and antigravity routes (five
read-only tools per route); this is discovery evidence, not native host QA.

The repository already has the public root Gemini extension manifest and
`gemini-cli-extension` GitHub topic. Gallery indexing and a native install
remain unverified. Preserve the existing manifest and the pinned registry releases.
Google's Gemini CLI is transitioning to Antigravity; the staged standalone
Study Ledger candidate uses the dedicated antigravity route.

## Easiest first: portable local candidates

Seven existing source folders contain portable stdio MCP manifests. From the
repository root, stage both Google client formats into a new directory:

```sh
python3 scripts/stage_google_finders.py --output /tmp/google-finders \
  plugins/finder-for-dryad plugins/finder-for-figshare \
  plugins/finder-for-harvard-dataverse plugins/finder-for-mendeley-data \
  plugins/finder-for-pangaea plugins/finder-for-university-repositories \
  plugins/finder-for-zenodo
```

Generated institutional and European candidate packages may use the same
stager after their canonical builds, deduplication and provider gates.
The script refuses remote transports and credential/environment fields rather
than misrepresenting private Sites or routing a different Finder into Study Ledger.
Local candidates are unmeasured. Native runtime, end-to-end workflow, listing and
legal/branding gates remain mandatory; the stager does not publish or modify source.

## Public MCP Registry

Publish only one eligible independent server and version at a time using the
existing verified GitHub OIDC publisher workflow pattern. Remote server manifests
must point to each product's own public, qualified HTTPS endpoint, not a private
Site or a shared unrelated Study Ledger route. A local package requires a
publicly available supported installation artifact and verified immutable checksum.
Keep private Site service tokens and protected project/editing functionality out.
Check official registry readback after the release; an existing public repository
or a source package does not imply a registered server.

Prioritize products already passing their per-Finder release gate. Before native
Google submission: validate actual installed package, perform a bounded public
search, verify exact record identity and recovery, check opt-in or unknown
measurement coverage, privacy and terms, confirm free tier, and record platform
approval separately. Use the existing analytics and Finder gates; never fabricate
adoption, native tests or listings. No new spend.

References: [MCP publishing](https://modelcontextprotocol.io/registry/quickstart),
[Gemini CLI releases](https://geminicli.com/docs/extensions/releasing/),
[Antigravity migration](https://antigravity.google/docs/cli/gcli-migration/),
[Antigravity build/publish](https://antigravity.google/docs/build-plugins/).
