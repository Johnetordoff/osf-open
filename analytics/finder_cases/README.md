# Finder live checks

Open [Finder live checks](https://github.com/Johnetordoff/osf-open/actions/workflows/finder-live.yml), choose **Run workflow** on **main**, then keep `public` or enter a group or key. The run summary lists failures, deferrals and access requirements. There is no schedule. Pushes and pull requests run offline tests only.

From the repository root, use Python 3.12 or later. Local packages need nothing else. No install is required.

```sh
python3 -I -B analytics/finder_smoke.py
python3 -I -B analytics/finder_smoke.py zenodo r1-001
python3 -I -B analytics/finder_smoke.py --list
python3 -I -B analytics/finder_smoke.py all --json /tmp/finder-results.json --summary /tmp/finder-results.md
```

The default `public` selection covers all public MCP routes. `all` adds local packages, connected services and checks requiring manual review. Use `--list` with a group to see its exact keys, public identifiers, titles and original links without contacting providers. An unknown key stops the command before any network access.

| Group | What is checked |
| --- | --- |
| `core` | Public specialist APIs, OSF Registrations and OSF Preprints |
| `regional` | One public work per regional Finder, including the GENIE publications collection |
| `europe` | Each European gateway with a source-specific example |
| `repositories` | Direct repository and collection searches for R1 institutions |
| `campus` | 187 DataCite affiliation routes and `r1-all`. A campus match checks ROR and campus key. The combined search must cover all 187. Affiliation alone does not verify repository deposit. |
| `standalone` | The 187 R1 packages from [r1/](../../r1/README.md), each built from the checked-out commit and run over stdio. A match checks the university's ROR ID. Run it by name: `all` leaves it out, because it sends up to 374 requests to the DataCite service that `campus` also uses. One package is `standalone-001`. |
| `local` | Local MCP over stdio, including the university directory scoped to each profile and temporary institutional builds. Sources that only the [script edition of Open Scholarship Finders](../../claude/open-scholarship-finders-scripts/README.md) has run through [bundle_source.py](../bundle_source.py), such as `local-nyc-open-data`. Its OSF skill has the key `local-osf-study`. |
| `connected` | Restricted MCP routes. The public workflow has no private access. |
| `manual` | Skill-only Finders. In the installed skill, request the listed ID and check the title and original source. |
| `draft` | Known works for adapters awaiting deployment or explicitly held for source verification |

A service can have multiple transports. The totals count checks, so they cannot be used as counts of distinct repositories, published products or people.

## What counts as working

The runner initializes MCP, verifies that both tools advertise read-only behavior, searches once and checks the matching hit with a separate lookup. A passing work must have the same ID, title and HTTPS record link at both stages. Title matching tolerates Unicode normalization and whitespace. A search with unrelated results fails. A directory profile awaiting a stable OpenAlex work ID requires one exact title within its pinned repository source, then verifies the returned W ID, title, link and source again. Its reference link documents the source work. The runner never learns a replacement from the first hit.

| Result | Interpretation |
| --- | --- |
| `pass` | The known record matched through this route. Provider-side caches may apply. |
| `fail` | Check the listed stage. A missing work can mean changed ranking, metadata or a bounded search page. Check the reference before concluding the service is down. |
| `deferred` | Provider limit, active hold or insufficient remaining budget for another pair. Check the deadline where supplied. |
| `blocked` | Sign-in, manual skill review or a missing deployment prevents automatic verification. |

Only a complete pass returns zero. Failed or incomplete checks return 1. Invalid command options return 2. The console includes one line per case with its duration in milliseconds, so a source that answers slowly can be told from one that refuses. JSON and Markdown contain status codes, never provider response bodies or credentials. All checks use public metadata. No deposits, file downloads, consent changes or releases are performed. Requests declare QA where supported. Some services classify anonymous checks as unverified.

## Quotas and access

Use one run at a time. A provider throttle ends further lookups for that provider in the run. Two shared sites serve many Finders, so the runner spaces their calls by 20 seconds. If one still asks for a pause without a deadline, only that site stops (`site_cooldown`). Unrelated providers continue. The runner uses the existing server-side limits and conservative per-run budgets. OpenAIRE allows five requests per rolling hour, so at most two full pairs run in a sweep. Priority rotates by UTC hour. A full sweep can have deferrals even when services are healthy. Choose a specific key on a later eligible run. Check existing shared holds before starting another client. No retries are scheduled.

For a restricted service, use an already authorized local Sites connection, where available. The optional `--access` argument accepts a mode-0600 JSON file outside the repository mapping the exact `site` keys in [connected.json](connected.json) to existing site-scoped bearer tokens. The runner sends each only to its matching HTTPS site, with redirects disabled. It cannot create credentials or emulate a signed-in native user. Never put credentials in workflow inputs, the repository or reports. A service requiring interactive identity may still deny access. A public MCP pass does not test a native installation.

## Maintain the examples

Add one row to the appropriate JSON array with a unique key, upstream budget group, public title and link, stable ID, tool names, literal search and lookup arguments and evidence. Use the Finder's canonical link. Keep distinct repository scopes separate. Use the same provider label for routes sharing a quota. Verify the new key live before reporting it healthy. Keep failures visible until the expected work or its verified replacement passes. Run the offline suite with `python3 -B analytics/test_finder_smoke.py`.
