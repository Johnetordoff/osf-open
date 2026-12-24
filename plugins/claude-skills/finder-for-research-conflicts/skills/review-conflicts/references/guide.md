# Finder for Research Conflicts

John Tordoff · Open Scholarship Framework · Beta 0.1.4

Compare published funding and affiliation names from a Crossref DOI with organizations selected from public disclosures. Flag exact normalized matches and missing evidence. No misconduct findings or personal scores.

## Tasks

- Which organizations are listed as funders on this DOI?
- Compare organization names across these three disclosure lists.
- Flag missing disclosure evidence for editorial review.

## Inputs and results

Use one optional Crossref doi plus optional arrays funding, affiliations and interests containing up to 15 public organization names each. Supply at least one field with data. Only the selected DOI leaves the device. Omit it for offline comparison. Never collect personal names or unpublished disclosures. Compare exact names after Unicode and whitespace normalization, noting abbreviations and incomplete registry data. No shared name or absence proves a conflict. Never infer misconduct, score people or send messages.

## Local command

From the skill folder, save the following example as selected.json. Run `python3 -I -B scripts/run.py --check < selected.json`. The example uses local illustrative flags or organizations.

```json
{
  "funding": [
    "Example Foundation"
  ],
  "affiliations": [
    "Example University"
  ],
  "interests": [
    "Example Foundation"
  ]
}
```

Use one UTF-8 JSON object up to 32 KiB. Topic values accept 3–75 characters and up to eight words. Queries are bounded to one page. An exact identifier or local check has no pagination. Exit 0 means processing completed, including possible empty or ambiguous results. Exit 2 with JSON means unverified. Check the supplied field names, network and source. A 404 may mean a different registry or a private record. Observe any provider hold and Retry-After before a future run. This tool makes at most one request and maintains no shared scheduler.

## Privacy and help

Only the described public fields go to the provider over HTTPS. Providers can observe network metadata. Keep result files private. Chat and file handling depend on your host. No built-in telemetry, credential storage or external writes. This optional Finder does not automatically connect to Study Ledger.

[Provider documentation](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [Help desk](https://openscholarshipframework.org/help/)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
