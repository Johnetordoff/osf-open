# Study Ledger for Claude

Compare a public preprint with a registration before drawing conclusions about the study. Study Ledger checks whether the preprint explicitly links to the selected registration, compares the dates and returns the two sources. It can also find public projects, registrations and preprints by title, retrieve record details, list contributors and browse file metadata.

## Install

In Claude's plugin manager, upload [the Claude ZIP](https://raw.githubusercontent.com/Johnetordoff/osf-open/main/study-ledger/downloads/0.3.2/study-ledger-claude-code.zip) if your account allows custom plugins. In Claude Code, use the publisher's marketplace instead.

```sh
claude plugin marketplace add Johnetordoff/osf-open
claude plugin install study-ledger@osf-open-plugins
```

Start a new session and approve the public Study Ledger connection if prompted. No Python installation, API key or OSF account is required. If your client imports only the skill, add `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/claude-code` as a custom connector without authentication. Use a single connection. To remove the plugin, uninstall it in the plugin manager and remove any connector you added manually.

## Try it

- Does preprint kqxy8_v1 link to registration h79ws? Compare the dates and cite both records.
- Find two public OSF registrations with coastal in the title. Show their links.
- List the public files on OSF project ywsdm. Which files have a size available?

A link and a date interval cannot establish adherence to a study plan. Review the original documents before interpreting the evidence. The tools cannot read private records, download file contents or change OSF.

## Privacy Policy

Send only public search terms and record or folder IDs. The plugin uses a read-only service hosted on Cloudflare that queries the Open Science Framework API. Study Ledger does not save queries. Your assistant, Cloudflare and OSF have separate policies. Keep personal information, unpublished work, tokens and private links out of requests and public issues.

[Privacy](https://study-ledger-research.pages.dev/privacy) · [Terms](https://study-ledger-research.pages.dev/terms) · [Support](https://study-ledger-research.pages.dev/support) · [Source](https://github.com/Johnetordoff/osf-open/tree/main/study-ledger)

Free MIT software by John Tordoff. Independent of the Center for Open Science. Your assistant provider may charge for its services.


## Optional installation measurement
When your client supports custom headers, explicitly opt in with `X-Analytics-Opt-In: 1` and `X-Analytics-Installation` set to a locally generated persistent random 32-hex identifier (not an account/device ID). Without consent or header support, the named route measures aggregate calls only. Do not share credentials or IDs publicly. See https://open-scholarship-analytics.john-e-tordoff.workers.dev/privacy.

