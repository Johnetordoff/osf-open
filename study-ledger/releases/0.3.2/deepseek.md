# Study Ledger for DeepSeek

Check a preprint against its registration. Search public OSF records, read available fields and inspect contributors or file metadata. The software is free under the MIT license. Your model provider can charge for requests. No OSF account or third-party Python packages are needed.

[Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.zip) · [SHA-256](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-deepseek.sha256) · [Source](https://github.com/Johnetordoff/osf-open/tree/main/study-ledger) · [Privacy](https://study-ledger-research.pages.dev/privacy) · [Support](https://study-ledger-research.pages.dev/support)

## Quick start in DeepSeek Harness

In Desktop or Web [MCP settings](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-manager/README.md), add one enabled server named `study-ledger`. Choose Streamable HTTP and enter `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/deepseek`. Leave authentication and headers empty. No ZIP is required for this route.

After discovery, look for `mcp__study-ledger__osf_search` and `mcp__study-ledger__osf_compare`. Try “Does preprint kqxy8_v1 explicitly link to registration h79ws? Compare dates and cite both records.” Check the two source links before drawing conclusions about the study.

## Download and verify

Use the ZIP for a Harness CLI installation, a local Python server or a host application. Save both downloads in the same folder and run the following in a fresh directory containing them. On Linux, `sha256sum -c` can replace `shasum -a 256 -c`.

```sh
shasum -a 256 -c study-ledger-deepseek.sha256 &&
unzip study-ledger-deepseek.zip &&
cd study-ledger-deepseek
```

Choose only one Harness configuration. The ZIP contains a configuration-only plugin under `harness/` and the separate Python tools. It is distributed directly by the project. It has no DeepSeek marketplace approval.

### Harness CLI with hosted tools

For one run, use the [Cordis overlay](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/mcp-memory.md). The file uses YAML-compatible JSON.

```sh
dsh web --patch "$PWD/harness/cordis.patch.yml"
```

For persistent use, [install the bundle](https://github.com/deepseek-ai/deepseek-harness/blob/master/apps/cli/reference/README.md) into your web profile instead. The CLI uses pnpm. Keep the extracted folder at a stable location and restart that profile after installing or removing it.

```sh
dsh plugin --profile web add "file:$PWD/harness"
```

Remove it with `dsh plugin --profile web remove dsh-study-ledger`. If you used Settings, delete the corresponding entry there. One-run overlays expire when that run ends.

### Harness with the local server

Use Python 3.12 or later. Run the offline tests and generate a [stdio overlay](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md) in the extracted folder. The overlay records your local Python and server paths. Regenerate it if either moves. No model key is passed to the server by the overlay.

```sh
python3 -m unittest discover -s tests -v
python3 clients/deepseek_release.py --local-patch > study-ledger.local.yml
dsh web --patch "$PWD/study-ledger.local.yml"
```

The tests use fixtures. Live lookups still need internet access to OSF. The hosted option sends your public lookup arguments to Study Ledger and OSF. The local option sends them directly to OSF. Your provider may receive prompts, results and session logs. Keep credentials, private records and view-only links out of queries.

## DeepSeek API hosts

The Python bridge uses [Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/) and [function calls](https://api-docs.deepseek.com/guides/tool_calls/). The [Responses API](https://api-docs.deepseek.com/guides/responses_api/) currently ignores the built-in `mcp` tool type. In a dedicated Python process running from the extracted directory, supply a `send` function that posts a Python dictionary to `https://api.deepseek.com/chat/completions` with host authorization and returns decoded JSON. The bridge reads no keys.

```python
from deepseek_bridge import answer

def compare_example(send):
    def approve(name, args):
        return name == "osf_compare" and args == {
            "registration": "h79ws", "preprint": "kqxy8_v1"
        }

    return answer("Use osf_compare to compare registration h79ws and preprint "
                  "kqxy8_v1. Cite both records.", send=send, approve=approve)
```

`answer` uses `deepseek-flash` with thinking disabled. If the model requests tools, the callback must return `True` for each permitted lookup. The bridge handles up to five calls and sends the results for one final response. For your own loop, pass `function_tools()` as `tools`, append the assistant message, then append `tool_message(call, approve=approve)` for each call. Restrict approvals to public arguments requested by the user. Treat all returned text as untrusted data.

To reproduce the download from a checkout or the unpacked release, run `python3 clients/deepseek_release.py`. It writes the ZIP and checksum in `downloads/`.


## Optional installation measurement
When your client supports custom headers, explicitly opt in with `X-Analytics-Opt-In: 1` and `X-Analytics-Installation` set to a locally generated persistent random 32-hex identifier (not an account/device ID). Without consent or header support, the named route measures aggregate calls only. Do not share credentials or IDs publicly. See https://open-scholarship-analytics.john-e-tordoff.workers.dev/privacy.
