# Public OSF clients

From this checkout or the extracted public bundle, run the following with Python 3.12 or later. No pip packages or account are required.

| Command | What it starts |
|---|---|
| `python3 -I -B openosf_public.py kit -h` | Public API Kit commands |
| `python3 -I -B openosf_public.py kit study project ezcuj` | A project overview, contributors and root file names in three requests |
| `python3 -I -B openosf_public.py plugin` | OSF Open with four read-only MCP tools over stdio |
| `python3 -I -B openosf_public.py ledger` | Study Ledger with five read-only MCP tools over stdio |

For local MCP clients, use the absolute path to `openosf_public.py` and choose one server per process. No environment variables or tokens are required. Both servers also support `--http` on loopback for development. Leave the listener on loopback.

The entry point loads only the anonymous transport in `openosf/public.py` and the chosen public adapter. It keeps the API Kit’s pacing and the local Study Ledger server’s bounded 429 retry. The transport accepts a limited set of public metadata GETs at the official API, rejects new destinations and unknown query parameters, and limits each body to 4 MiB. Public visibility, withdrawal and field restrictions stay in the original adapters. When metadata for a record, linkage or tool is unavailable, report the gap. A DOI match by itself cannot establish adherence to a protocol.

Use public keywords and identifiers only. Keep private information, view-only links and secrets out of all arguments. OSF public queries are sent to its API. The public clients do not sign in, upload, download file contents or edit OSF records.

From a full checkout, run `python3 -B -m unittest discover -s tests -p test_public_clients.py` for offline verification and `python3 -I -B scripts/build_public_clients.py` for an independent ZIP and SHA-256 in `dist/`. This distribution deliberately excludes the protected file client, OAuth and user configuration. Earlier pinned downloads and the hosted worker retain their own release process.
