# Finder for Study Families

Beta 0.1.4 · John Tordoff · Open Scholarship Framework

Trace explicit links between preprints and published articles. Flag shared trial identifiers and duplicate DOIs. Keep study eligibility decisions with the reviewer.

## Try these tasks

- Show which preprints and journal articles explicitly link to each other.
- Build a timeline of publication versions.
- Flag shared trial numbers before I pool results.
- Identify linked versions that still need an exact lookup.
- Separate repeated DOI entries from distinct papers with similar titles.
- Draft a screening note on the remaining checks for double counting.

## Reading the results

Select Crossref and DataCite DOIs for preprints, protocols, registrations and reports. Review publication_timeline, relationships, shared_trial_ids, duplicate_doi_positions and unresolved_positions. Read relationships left to right. Preserve date precision and user-supplied roles separately. Keep publication dates distinct from study conduct. Flag links to unchecked records. Crossref NCT numbers can flag overlap for review. A shared identifier, similar title, common author or citation does not prove shared participants. Check recruitment, site, outcomes, sample sizes and eligibility. Never merge or exclude automatically. There is no direct trial registry search.

## Run locally

From this skill directory with Python 3.10 or later, save the array below in selected.json and run `python3 -I -B scripts/run.py --public < selected.json`. This triggers real provider lookups. Skip previously tested examples during hold periods.

```json
[
  {
    "source": "crossref",
    "id": "10.1364/opticaopen.29459153.v1",
    "role": "preprint"
  },
  {
    "source": "crossref",
    "id": "10.1364/OE.572415",
    "role": "report"
  }
]
```

Use a JSON array of 1–12 records up to 32 KiB. Select source crossref or datacite for plain public DOIs and HTTPS doi.org links. Use role auto, paper, data, code, supplement, protocol, preprint, registration or report. Supplied roles describe intention. Source metadata remains separate. Unsupported IDs remain unresolved. Only exact lookups are supported. No pagination, crawling or automatic follow-up to linked works.

Exit 0 means all IDs matched metadata. Review the findings even then. Exit 1 indicates invalid input. Exit 2 with JSON means some positions remain unverified. Check holds for HTTP status and any Retry-After. A 404 may indicate a private record or another registry. A hold stops further lookups for that provider within the batch. No shared scheduler, persistent state or automatic retries. Avoid overlapping probes.

## Privacy and support

This optional Finder runs locally. Only selected identifiers go to the chosen registry over HTTPS. Providers receive network metadata. No keys, analytics, remote storage or repository writes. The host's handling of chat and files still applies. Keep outputs private. Transfer selected public evidence manually to Study Ledger if desired.

[Crossref relationships](https://www.crossref.org/documentation/schema-library/markup-guide-metadata-segments/relationships/) · [DataCite](https://support.datacite.org/) · [Report an issue without sensitive material](https://github.com/Johnetordoff/osf-open/issues)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
