# Study Ledger Review

This review companion uses Study Ledger 0.3.2. It is an independent Open Scholarship Framework tool by John Edward Tordoff. The Center for Open Science develops the Open Science Framework and does not operate or endorse this initiative. [About](https://openscholarshipframework.org/about/)

## Run a review

Try [the browser review](https://study-ledger-research.pages.dev/review) or unpack the archive in a fresh folder and use Node.js 24 from its root.

```sh
node review/cli.mjs cases.json > review.html
node review/cli.mjs cases.json --json > review.json
```

The included cases are synthetic and require no external data. Replace them with 1–50 JSON objects in an array. Each row can have a label and two evidence objects, `plan` and `report`. Each side accepts `primary`, `secondary`, `sample`, `analysis`, `text` and a source locator such as a field or page. Supplied evidence takes priority over public excerpts.

For public OSF metadata, add both `"registration":"h79ws"` and `"preprint":"kqxy8_v1"` to the same row. Omit both to compare your own excerpts. The optional `finders` array accepts up to five public references per case, for example `["zenodo:10916799"]`. Supply `doi` to check a specific expected DOI. Public lookups require a connection. Keep sensitive data out of every identifier. Review the sources and redact excerpts from exported reports before sharing.

## Choose an institutional repository

Open **Publishing-Gateway.html** in a browser to choose an institution, prepare a local draft and save a destination for another study. Sign in separately with the institution. The file works offline until you follow an external link.

Search the bundled directory offline by institution, location or repository. The first command below lists matching campuses. Copy a specific entry’s `repositories[].id` into the second command in place of `ID` to save a portable destination. An empty list means the campus has no selectable repository here. A Finder profile only helps you discover records.

```sh
node review/cli.mjs --institutions "Harvard"
node review/cli.mjs --gateway ID > destination.json
node review/cli.mjs destination.json --gateways
```

To choose a different destination for each study, set `"gateway": "ID"` on each applicable row in your local cases file and run `node review/cli.mjs cases.json --gateways`. Match each result to its row number, starting at 1. The command omits labels and excerpts. The usual review reports stay separate.

`author_guide` includes a link to submission instructions. For `repository_only`, ask the repository about eligibility and deposits. Rows without a selection show `unselected`. An unknown choice shows `invalid` and sets exit status 1. Check the exact collection, permissions, author consent, rights, fees and embargo before signing in and submitting at the institution. The directory commands stay offline and grant no access.

## Connecting a host

Use just one connection for each client. The remote connection offers five public OSF metadata tools, without a key. The review skill guides the use of local or browser analysis. Hosts that only import the connection can use the included skill as a manual guide. Check that the server lists five tools. Try “Does preprint kqxy8_v1 link to registration h79ws? Cite both records and compare their dates.” The expected result is an explicit link and an 18-day interval. Verify availability before interpreting a failed request. A date gap does not establish adherence or when data collection began.

The connector identifies the chosen platform for aggregate statistics. No tracking identifier is bundled. Optional installation counts require consent and a client that supports secure custom headers. Generate a random 32-hex identifier once on that device after consent and set X-Analytics-Opt-In to 1 and X-Analytics-Installation to that identifier. To stop, remove both headers. Never use an account or device ID. To voluntarily link an account instead, visit [account linking](https://osf-open-research.johnetordoff.chatgpt.site/account-link) and store the platform-specific X-OSF-Account-Measurement token only in secure host settings. Remove it to stop. Never post or commit it. Installation and linked-account pseudonyms are retained up to 35 days. Account linking and installation measurement are optional. Public identifiers and search terms reach the requested providers. Hosts may retain activity or charge for model usage. No model is needed for the CLI.

[Privacy](https://open-scholarship-analytics.john-e-tordoff.workers.dev/privacy) · [Optional feedback](https://osf-open-research.johnetordoff.chatgpt.site/feedback) · [Report a problem with a public example](https://github.com/Johnetordoff/osf-open/issues)
