# Finder for Negative Results

John Tordoff · Open Scholarship Framework · Beta 0.1.4

Screen one page of Crossref titles for null-result language and verify selected records by DOI. Separate possible commentary from papers requiring outcome review. Read the full study before interpreting any effect.

## Tasks

- Find reports mentioning null results in psychology.
- Check the DOI of a candidate paper and show the exact title.
- Flag titles that may discuss publication bias rather than original results.

## Inputs and results

Use either topic or doi. With topic, optionally specify phrase as null results, no association or no significant difference. The topic and phrase go to Crossref. Up to eight records are screened locally for selected title cues in the six languages. Include exact title signal, links, dates and any methods or commentary flags. When `topic_in_title` is false, no word of the topic is in the title, so the record may be about null results in general. Verify the outcomes, uncertainty, power and publication type separately. A null test does not establish no effect. A zero-match screen is inconclusive.

## Local command

From the skill folder, save the following example as selected.json. Run `python3 -I -B scripts/run.py --check < selected.json`. The example performs a real public metadata check. Avoid repeated calls.

```json
{
  "topic": "learning",
  "phrase": "no significant difference"
}
```

For topic search, add `--language fr` after `--check` to append a French search term. Choose `ar`, `zh`, `en` (default), `fr`, `ru` or `es` for the search language. The topic and any DOI stay unchanged. Keep the JSON `phrase` choice in English. This still sends one query. The checker screens all returned titles for selected wording in the six languages. It can miss variants, and a title cue always needs review.

Use one UTF-8 JSON object up to 32 KiB. Topic values accept 3–75 characters and up to eight words. Queries are bounded to one page. An exact identifier or local check has no pagination. Exit 0 means processing completed, including possible empty or ambiguous results. Exit 2 with JSON means unverified. Check the supplied field names, network and source. A 404 may mean a different registry or a private record. Observe any provider hold and Retry-After before a future run. This tool makes at most one request and maintains no shared scheduler.

## Privacy and help

Only the described public fields go to the provider over HTTPS. Providers can observe network metadata. Keep result files private. Chat and file handling depend on your host. No built-in telemetry, credential storage or external writes.

[Provider documentation](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [Help desk](https://openscholarshipframework.org/help/)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
