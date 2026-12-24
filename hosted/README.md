# Hosted Finder sites

Request-limit fixes for the two shared ChatGPT Sites:

- `regional/`: https://regional-research-finders.johnetordoff.chatgpt.site
- `repositories/`: https://r1-repository-mcp-finders.johnetordoff.chatgpt.site

**The live sites are newer than this source.** The repository site lists 33 routes and this copy has 7 of them. The regional copy may also differ. Do not deploy these folders over a live site. Apply the changes below to each site's current source.

The copies come from the `regional-mcp-registry-2026-12-20` and `r1-mcp-registry-2026-12-20` branches.

`repositories/r1.mjs` adds 13 R1 routes that are not live yet. See [how to deploy them](../university/OPENAI-HANDOFF.md#deploy-the-13-routes).

## What was wrong

- A request that arrived within about two seconds of another was refused.
- The repository site allowed 20 source requests an hour for everyone, and 5 per university. Every search downloaded the same collection page again.
- The regional site used up its hourly budget even while a source had asked for a pause.
- A refusal did not say why, or when to try again.

The live regional site also refuses requests to every source at once, which this copy does not do. On December 23, 2026 it stopped after about nine requests to different sources, sent about 20 seconds apart. Over a minute later one request worked and the next was refused. This looks like a small rolling limit on the whole site.

## Changes to apply

1. Add `limits.mjs` to both sites and run `0001_source_page.sql` as a new database migration.
2. Replace the inline `direct_rate` and `provider_hold` checks with `takeSlot`. Keep recording a source's requested pause.
3. Repository site: use `collectionPage`, `search` and `lookup` from `repositories/adapters.mjs`, for every collection. DSpace and other non-Digital Commons routes need their own version of the same page reuse.
4. Regional site: reuse the OpenDataPhilly, GENIE and DVRPC catalog pages with `sharedPage`.
5. Regional site: find the whole-site limit in the live source and remove it. Keep the limit for each source.
6. Return `limitDetails(error)` with a refusal, and update the privacy sentence on each home page.

Never pass a search or its results to `sharedPage`. It is only for pages that are the same for everyone.

## Limits

| Source | Before | After |
| --- | --- | --- |
| Digital Commons, all collections | 20 an hour | 60 an hour |
| Each Digital Commons host | 5 an hour | 10 an hour |
| GBIF, Socrata catalog and DataCite | 40 an hour each | 240 an hour each |
| Other regional sources | 40 an hour each | Unchanged |

These are this project's own limits, not published source limits. Spacing between requests and pauses requested by a source are unchanged.

## Check

```sh
node --test hosted/hosted.test.mjs
```

After deploying, run the **Finder live** workflow for `regional` and then `repositories`.
