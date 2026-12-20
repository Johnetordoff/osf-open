# Study Ledger

This read-only public-record comparison integration is a component of the independent Open Scholarship Framework's flagship Study Ledger research organization product. Finders and Publishers are optional standalone or Study Ledger-connected integrations. The existing plugin's scope, identifiers, and permissions remain unchanged; workspace or publishing features are not implied by this package.

**Free, MIT-licensed research software by John Tordoff.** [Install](clients/INSTALL.md) · [Platform and Live documentation](docs/PLATFORMS.md) · [Contribute](CONTRIBUTING.md)

Does a preprint link to the registration you found? Study Ledger checks the exact public identifiers, compares the reported dates, and flags missing evidence. A missing link is inconclusive. Compare methods and outcomes with the original manuscript before drawing conclusions.

Explore public [Open Science Framework](https://osf.io/) research from ChatGPT or another Model Context Protocol (MCP) client. Search by title, read a registration, check a preprint version, identify contributors, and find shared research materials. Each result includes source links.

## [Review one study or a batch](https://study-ledger-research.pages.dev/review)

Compare primary and secondary outcomes, sample counts and statistical methods. Add a public OSF registration and a versioned preprint, supply excerpts locally, or combine both. Check public dataset identifiers through Finder and export an HTML or JSON report. See the [review guide](review/README.md) and [tested client downloads](downloads/review-2026-12-20/).

## Try a real example

Ask “Does preprint kqxy8_v1 link to registration h79ws? Cite both and tell me how many days apart they are.” The [preprint](https://osf.io/preprints/socarxiv/kqxy8_v1/) lists the [registration](https://osf.io/h79ws/) in its preregistration links. The recorded dates are November 27 and December 15, 2026, an 18-day interval. The check compares calendar dates, independent of clock time. Negative intervals mean the supplied preprint date comes first.

## Try it in ChatGPT

If your account has the **OSF Open** plugin, select it in a new chat. Try one of these prompts.

- “Find two public OSF registrations with ‘coastal’ in the title. Summarize the first study’s planned methods and link to the registration.”
- “Open https://osf.io/ywsdm/ and list the contributors and public folders. Which files are in the code folder?”
- “Compare the primary outcomes in this registration with the manuscript I attached. Cite the registered fields and manuscript pages, and flag missing evidence.”

Try the [public example](https://study-ledger-research.pages.dev/example). For a new ChatGPT connection, add `https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/chatgpt` as a custom MCP server without authentication where supported. This route identifies the client platform. See the [installation guide](clients/INSTALL.md) for other clients and [optional measurement](clients/MEASURED_REMOTE.md). Existing shared connections continue to work. The [hosted adapter](chatgpt/README.md) has a separate access policy for each deployment.

## Tools in 0.3.2

| Tool | Required inputs | Result |
| --- | --- | --- |
| `osf_compare` | `registration`, `preprint` | Explicit preregistration link check, signed day difference, field inventory, citations and evidence gaps. |
| `osf_search` | `kind`, `query` | Case-insensitive title matches with IDs, excerpts and source links. |
| `osf_fetch` | `kind`, `identifier` | Public metadata, available registration answers, dates, DOI and preprint links. |
| `osf_contributors` | `kind`, `identifier` | Contributor names in OSF order, profile links where available and bibliographic credit. |
| `osf_files` | `kind`, `identifier` | OSF Storage file and folder metadata. Pass a returned `folder_id` to browse a subfolder. |

Use `project`, `registration`, or `preprint` for `kind`. Supply a public OSF ID, a versioned preprint ID such as `6sbgu_v2`, or a clean OSF record link. Cite the returned preprint version.

In the current source checkout, you can also pass a search result’s `api_url` directly to `osf_fetch`, `osf_files`, or `osf_contributors`. Keep the same `kind`. For a registration, you can paste an OSF DOI such as `10.17605/OSF.IO/H79WS` or its `https://doi.org/` link. Omit credentials, query strings and fragments. Older downloads may require the record ID.

Lists accept `limit` from 1 to 10 and `page` from 1 to 1,000. Search defaults to five results and the other lists default to ten. Continue with `next_page` and keep the other arguments unchanged. `total` is OSF's count when available. `omitted` counts unavailable or skipped records on the returned page. Pages can change as OSF updates.

The [study review workflow](skills/review-study/SKILL.md) guides an assistant through comparing a registration with a preprint or a supplied manuscript. It asks for evidence on both sides and flags gaps for human review.

## Run locally

Use Python 3.12 or newer. The local server requires only the standard library. Public OSF reads require no API key or OSF login.

```sh
git clone https://github.com/Johnetordoff/osf-open.git
cd osf-open/study-ledger
python3 -m unittest discover -s tests -v
```

A compatible plugin host can load [plugin.json](plugin.json) and [mcp.json](mcp.json). For a standalone stdio MCP client, use `python3` with the absolute path to `server.py` as its argument. To exercise discovery and a live call from a shell, run

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 server.py
printf '%s\n' '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"osf_files","arguments":{"kind":"project","identifier":"ywsdm","limit":3}}}' | python3 server.py
```

For local HTTP clients, run `python3 server.py --http --port 8765` and send a JSON POST to `http://127.0.0.1:8765/mcp`. The development listener is loopback-only and rejects browser origins and nonlocal Host headers. Keep it local. For ChatGPT, see the [hosted adapter](chatgpt/README.md) or the [OpenAI connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt).

## Check client packages offline

The repository's Codex configuration uses the 0.3.2 HTTP route. The bundled
0.3.2 Claude and Gemini launchers still use local Python over stdio.
The test command above exercises both transports, checks the older shared
endpoint in historical downloads, and rebuilds all four 0.3.2 ZIPs in a
temporary directory for a byte comparison. See the
[release record](releases/0.3.2/README.md) for native-client coverage.

To reproduce the 0.3.2 archives from this directory, use a fresh output folder.

```sh
python3 -B releases/0.3.2/rebuild.py --out "$(mktemp -d)"
```

The optional standalone rebuild helper inside the extracted **0.3.2 DeepSeek
ZIP** expects a `downloads` directory. Within that extracted copy, run
`mkdir -p downloads` before `python3 -B clients/deepseek_release.py`. The
checkout's historical generator refuses to overwrite published archives.

## Use the Python API client

```python
from osf_api import compare, contributors, fetch, files, search

print(compare("h79ws", "kqxy8_v1"))

page = search("registration", "coastal", limit=3)
for hit in page["results"]:
    record = fetch(hit["kind"], hit["id"])
    print(record.get("title", record["id"]), record["url"])
    print(record.get("registration_responses", {}))

print(contributors("project", "https://osf.io/ywsdm/")["results"])
print(files("project", "ywsdm")["results"])
```

## OSF API and evidence limits

The [OSF developer documentation](https://developer.osf.io/) and [machine-readable API reference](https://developer.osf.io/swagger.json) describe the JSON:API resources. The client uses HTTPS GET requests under `https://api.osf.io/v2/`. The collection is `nodes` for projects, `registrations` for registrations, and `preprints` for preprints.

| Operation | OSF path and parameters |
| --- | --- |
| Title search | `/{collection}/` with `filter[title][icontains]`, `page[size]` and optional `page` |
| Read record | `/{collection}/{id}/` |
| Contributors | `/{collection}/{id}/contributors/` with `embed=users` |
| Storage | `/{collection}/{id}/files/osfstorage/` or `/{collection}/{id}/files/osfstorage/{folder_id}/` |

- OSF receives search terms and record or folder IDs. Keep private text, credentials and view-only links out of queries. Both adapters build requests from validated inputs and fixed OSF routes. They do not follow redirects or returned URLs.
- The code does not persist records, log queries, upload content or change OSF data. Hosts and OSF may have their own logging policies.
- Withdrawn records can be stubs. The tools verify the public parent and resolve the preprint version before listing files or contributors. File listings cover OSF Storage only. They do not read file contents.
- The `truncated` flag indicates excerpts or skipped fields. Registration answers are limited to 2,000 characters each and a combined budget of 16,000 characters. Structured attachments are omitted. An abstract cannot establish that a study followed its full plan.

The [MIT license](LICENSE) covers this software. Source records retain their own terms. This project is independent of the Center for Open Science and OpenAI.


### Chronology guard
A registration/preprint comparison reports a numerical calendar gap only if public preregistration metadata explicitly links the exact registration. If identity is unconfirmed, the separate source dates remain visible but the gap is null and chronology_status is unconfirmed_study_identity. Dates cannot demonstrate data-collection timing or adherence.
