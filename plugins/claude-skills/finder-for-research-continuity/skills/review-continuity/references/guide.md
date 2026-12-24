# Finder for Research Continuity

John Tordoff · Open Scholarship Framework · Beta 0.1.4

Prioritize up to 25 research assets using access dates, backup and stewardship flags. Optionally check a public GitHub repository. No file transfers, account changes or backup verification.

## Tasks

- Which project assets need a handoff in the next 30 days?
- Flag datasets without a successor or confirmed backup.
- Check if a public code repository is archived and draft a handoff checklist.

## Inputs and results

Supply assets with type data, code, notebook, protocol, paper or other. Optional flags institutional, backup, successor, export_allowed and persistent_id are true, false or null. Optional access_ends is YYYY-MM-DD UTC. Use array positions in place of personal details. Only optional github in owner/repository format goes to GitHub. Without it the workflow is offline. An expiry within 30 days or already past is urgent. Missing permissions block copying. Do not request credentials or transfer files. Confirm permission and restoration with the custodian.

## Local command

From the skill folder, save the following example as selected.json. Run `python3 -I -B scripts/run.py --check < selected.json`. The example uses local illustrative flags or organizations.

```json
{
  "assets": [
    {
      "type": "data",
      "institutional": true,
      "backup": false,
      "export_allowed": null,
      "successor": false
    }
  ]
}
```

Use one UTF-8 JSON object up to 32 KiB. Topic values accept 3–75 characters and up to eight words. Queries are bounded to one page. An exact identifier or local check has no pagination. Exit 0 means processing completed, including possible empty or ambiguous results. Exit 2 with JSON means unverified. Check the supplied field names, network and source. A 404 may mean a different registry or a private record. Observe any provider hold and Retry-After before a future run. This tool makes at most one request and maintains no shared scheduler.

## Privacy and help

Only the described public fields go to the provider over HTTPS. Providers can observe network metadata. Keep result files private. Chat and file handling depend on your host. No built-in telemetry, credential storage or external writes. This optional Finder does not automatically connect to Study Ledger.

[Provider documentation](https://docs.github.com/en/rest/repos/repos#get-a-repository) · [Help desk](https://openscholarshipframework.org/help/)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
