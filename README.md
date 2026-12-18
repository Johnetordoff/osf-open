# OSF Open

Open-source plugins and API tools for the [Open Science Framework](https://osf.io/).
This independent community project starts with a read-only MCP server for ChatGPT and other compatible clients.

**Try asking** “Find public registrations with ‘coastal’ in the title. Open one, show the planned outcomes and exclusion criteria, and cite the fields you used.”

## What works in 0.1.0

| Tool | Inputs | Output |
| --- | --- | --- |
| `osf_search` | `kind`, title `query`, optional `limit` from 1 to 10 | One page of public records with IDs, summaries and links. Defaults to five. |
| `osf_fetch` | `kind`, `identifier` | Public metadata, registration answers or available preprint links, with source URLs. |

Use `registration`, `preprint` or `project` for the kind. A preprint ID can include its version.
The [study review workflow](skills/review-study/SKILL.md) guides the assistant through comparing a registration with a preprint or a manuscript you supply. It asks for evidence on both sides and flags gaps for human review.

## Run locally

Use Python 3.12 or newer. No third-party runtime packages, API keys or OSF account are required.

```sh
git clone https://github.com/Johnetordoff/osf-open.git
cd osf-open
python3 -m unittest discover -s tests -v
```

**Standard input and output.** A compatible plugin host can use [plugin.json](plugin.json) and [mcp.json](mcp.json).
For a standalone MCP client, use `python3` with the absolute path to `server.py` as its argument.
To exercise discovery directly, run

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 server.py
```

**ChatGPT development.** Start the local Streamable HTTP endpoint with

```sh
python3 server.py --http --port 8765
```

The endpoint is `http://127.0.0.1:8765/mcp`. It accepts JSON POST requests from local MCP clients.
Use a [Secure MCP Tunnel or a secured HTTPS deployment](https://developers.openai.com/plugins/deploy/connect-chatgpt) for ChatGPT.
The loopback listener rejects browser origins and nonlocal Host headers. Keep it local.
A hosted service needs transport security, request limits and an explicit host and origin policy.
This repository contains source code. It does not provide a hosted endpoint or a directory listing.

## Use the API client on its own

```python
from osf_api import fetch, search

page = search("registration", "coastal", limit=3)
for hit in page["results"]:
    print(hit.get("title", hit["id"]), hit["url"])
    record = fetch(hit["kind"], hit["id"])
    print(record.get("registration_responses", {}))
```

## Privacy and evidence limits

- Only public HTTPS GET requests go to the [OSF API](https://developer.osf.io/). OSF receives the title query or record ID. Keep private text and credentials out of queries.
- The server does not log queries, store records, upload files, change OSF content or follow returned links. The host client and OSF may have their own logging policies.
- Search counts unavailable records under `omitted`. A withdrawn record may be a stub. Review withdrawal status and the version on the source page.
- The `truncated` flag indicates excerpts or skipped fields. Registration answers are limited to 2,000 characters each and a combined budget of 16,000 characters. Structured attachments are omitted. An abstract cannot establish that a study followed its full plan.
- The [MIT license](LICENSE) covers this software. Source records retain their own terms. This project is independent of the Center for Open Science and OpenAI.
