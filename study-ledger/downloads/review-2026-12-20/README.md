# Study Ledger Review 0.3.2

[Open the web app](https://study-ledger-research.pages.dev/review) · [Guide and evidence rules](../../review/README.md) · [Sample batch](../../review/clients/cases.json) · [Checksums](SHA256SUMS) · [Test results](Review-Client-QA.json)

Choose **Try sample excerpts**, then **Run review**. The synthetic study switches its primary and secondary outcomes, reports 105 observations against a target of 120 and changes the regression method. Download the cited HTML or JSON report. For a real record, choose **Use a public example**. Look for an explicit link and 18 calendar days between the registration and the preprint. Expect some fields to lack evidence. Remove the sample and use your own excerpts for a new review.

## Direct beta downloads · December 20, 2026

Each archive includes a client connection, a review guide, a local Node.js 24 command and synthetic examples. Extract one into a fresh folder and read its README. The browser and CLI handle up to 50 cases per batch. Hosted public record checks share a limit of 15 operations per minute per worker instance. Retry any marked rows after the hold.

| Client | Package | Installation tested with |
| --- | --- | --- |
| DeepSeek Harness | [Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/review-2026-12-20/study-ledger-review-deepseek.zip) | DeepSeek Harness 0.3.0-rc.4 |
| Codex | [Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/review-2026-12-20/study-ledger-review-codex.zip) | Codex CLI 0.172.0-alpha.2 |
| Gemini CLI | [Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/review-2026-12-20/study-ledger-review-gemini-cli.zip) | Gemini CLI 0.74.1 |
| Antigravity | [Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/review-2026-12-20/study-ledger-review-antigravity.zip) | Antigravity CLI 1.6.1 |
| Claude Code | [Download ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/review-2026-12-20/study-ledger-review-claude-code.zip) | Claude Code 2.1.352 |

In Codex and Claude Code, the [osf-open-plugins catalog](https://github.com/Johnetordoff/osf-open) offers `study-ledger-review`. Use a single connection for each host. For an offline example, run these commands inside any extracted folder.

```sh
node review/cli.mjs cases.json > review.html
node review/cli.mjs cases.json --json > review.json
```

For compatible remote clients including Claude, ChatGPT, Copilot, Cursor and VS Code, choose your [platform URL](../../clients/MEASURED_REMOTE.md) for Streamable HTTP. All 14 named routes returned five tools and server version 0.3.2. The comparison tool screens explicitly linked public OSF records. Use the web app or local command for manual excerpts, repository identifiers, batch review and downloads. The [MCP Registry entry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Johnetordoff%2Fstudy-ledger/versions/0.3.2) points to the hosted server.

## What was tested

The five published archives passed isolated client installation, and the seven client configurations in the [test results](Review-Client-QA.json) passed live SDK discovery and a public lookup. Testing used no paid model turns. Claude and ChatGPT have separate remote connection tests. Third-party directory approvals and real user counts remain unverified. [Source and reproducible builds](https://github.com/Johnetordoff/osf-open/tree/555ffa2a622a4360449816d2fa0cc27dd0a40ba4/study-ledger/review/clients)

Check any flagged change against the originals and amendments. A missing field, a different phrase or a matching identifier alone cannot settle whether a study followed its plan. Browser analysis keeps supplied excerpts on your device. Public lookup identifiers reach external providers. Reports may contain sensitive excerpts, so review before sharing. [Measurement options](../../clients/MEASURED_REMOTE.md) · [Voluntary feedback](https://osf-open-research.johnetordoff.chatgpt.site/feedback) · [Support](https://github.com/Johnetordoff/osf-open/issues)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework. The Center for Open Science develops the Open Science Framework independently and does not operate or endorse this initiative. [About](https://openscholarshipframework.org/about/)
