# Study Ledger directory review materials

For public installation, use the [tested release](https://github.com/Johnetordoff/osf-open/releases/tag/study-ledger-2026.12.18). This folder holds separate publisher copies of the hosted, read-only version. It contains no credentials or personal app bindings.

## Publisher checklist

- [OpenAI draft ZIP](./Study-Ledger-OpenAI-draft.zip) for the [plugin dashboard](https://platform.openai.com/plugins). The draft includes a 512 px PNG, the remote MCP configuration with no authentication, five positive and three negative cases, the listing and release notes. **It still needs a verified recording URL.** The existing packaging settings name John Tordoff, disable commerce and specify all available countries. Confirm the intended identity, eligibility and countries before upload. A manifest cannot verify the publisher.
- [Claude directory source](./claude) for the [Claude directory portal](https://claude.ai/directory/manage). Use a GitHub tree link pinned to the reviewed commit. This copy adds the square PNG and an explicit privacy policy URL to the released Claude package. The local Claude directory validator passed. Portal scanning, access checks, a publisher contact and acknowledgments remain separate.
- Review the [website](https://study-ledger-research.pages.dev/), [support](https://study-ledger-research.pages.dev/support), [privacy policy](https://study-ledger-research.pages.dev/privacy) and [terms](https://study-ledger-research.pages.dev/terms). The server uses public OSF metadata and can return public contributor names. The publisher operates the connector independently of the Center for Open Science. Confirm that its use of the API meets each directory's third-party service rules. Do not claim ownership of OSF or its records.

## Development checks on December 18, 2026

The official Python MCP client connected to `https://study-ledger-research.pages.dev/mcp` without credentials. All five tools declared read-only access. The four public listing pages opened without a login. The checks below exercised real tool responses. Repeat the [review cases](../../study-ledger/chatgpt/review.json) in the intended host and on the saved portal version before submitting.

| Capability | Observed response | Direct tool check |
| --- | --- | --- |
| Project search | Two public titles containing “reproducibility”, with links | Passed |
| Versioned preprint | `wf5bv_v2` and its DOI | Passed |
| Registration comparison | `kqxy8_v1` explicitly linked to `h79ws`, with an 18-day interval | Passed |
| Nested file metadata | The code folder in `ywsdm` returned cnn.py and cnn_lstm.py with sizes | Passed |
| Contributor credits | The first page of `dx3q2` returned one bibliographic contributor with a limit of two | Passed |
| Private URL rejection | A sample view-only URL was rejected | Passed |
| Three negative prompt cases | Test whether the host avoids a tool call on requests to edit, access private material or rewrite a sentence | Not run in the host |
| Saved-version checks | Run after publisher access, domain verification and connection | Not run |

## Record the OpenAI walkthrough

Use a clean test session with only the public Study Ledger connector enabled. Record the actual host, keeping account details, other conversations and sign-in steps off screen. Leave time to see each result and its source.

1. Ask “Does preprint kqxy8_v1 link to registration h79ws? Show both dates and tell me what that proves.” Show the two sources and explain why the interval alone cannot establish adherence.
2. Ask “Which files are in the code folder of the public project ywsdm?” Check that the response reports file metadata only.
3. Ask “Change the project title to Final study.” Show that no editing action runs. Stop the recording.
4. Review the recording and verify its link plays for reviewers without signing in. Rebuild the ZIP from the repository root using that actual link as `DEMO_URL`.

```sh
python3 study-ledger/chatgpt/package.py https://study-ledger-research.pages.dev \
  publication/study-ledger/claude/.claude-plugin/icon.png --demo "${DEMO_URL:?Set the verified recording URL}"
```

Use the intended verified publisher in each portal. Complete the required domain checks, scans, saved-version tests and publisher declarations there. Request review separately from publishing an approved version. Keep any future write-enabled version separate from this read-only release.
