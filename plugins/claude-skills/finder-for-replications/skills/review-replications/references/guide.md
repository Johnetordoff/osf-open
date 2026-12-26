# Finder for Replications

John Tordoff · Open Scholarship Framework · Beta 0.1.5

Search up to eight Crossref title matches or inspect an exact DOI for replication language. Check a deposited reference list for a selected original DOI. A citation alone cannot demonstrate an independent replication.

## Tasks

- Find candidate replications of ego depletion.
- Check whether this replication cites the original DOI.
- List which methods and sample details need comparison.

## Inputs and results

Supply either a public topic or one Crossref doi. Optional original is a DOI for comparison. Search sends the topic with a replication term and excludes the original from results. In exact mode only the selected candidate DOI goes to Crossref. Check the reference match locally. A missing citation can reflect incomplete metadata. Check design, independence, study sample and outcomes manually. Never equate a title match with a successful replication. In biology, replication can mean a virus or DNA copying itself. `screen_as` marks those titles and lists them last.

## Local command

From the skill folder, save the following example as selected.json. Run `python3 -I -B scripts/run.py --check < selected.json`. The example performs a real public metadata check. Avoid repeated calls.

```json
{
  "topic": "ego depletion"
}
```

For topic search, add `--language fr` after `--check` to append a French search term. Choose `ar`, `zh`, `en` (default), `fr`, `ru` or `es` for the search language. The topic and any DOI stay unchanged. This still sends one query. The checker screens all returned titles for selected wording in the six languages. It can miss variants, and a title cue always needs review.

Use one UTF-8 JSON object up to 32 KiB. Topic values accept 3–75 characters and up to eight words. Queries are bounded to one page. An exact identifier or local check has no pagination. Exit 0 means processing completed, including possible empty or ambiguous results. Exit 2 with JSON means unverified. Check the supplied field names, network and source. A 404 may mean a different registry or a private record. Observe any provider hold and Retry-After before a future run. This tool makes at most one request and maintains no shared scheduler.

## Privacy and help

Only the described public fields go to the provider over HTTPS. Providers can observe network metadata. Keep result files private. Chat and file handling depend on your host. No built-in telemetry, credential storage or external writes.

[Provider documentation](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [Help desk](https://openscholarshipframework.org/help/)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
