# Finder for Research Funding

John Tordoff · Open Scholarship Framework · Beta 0.1.4

Search the first ten posted Grants.gov opportunities for a public topic. Filter by a minimum closing date and list missing deadlines. Confirm eligibility and current terms with the agency.

## Tasks

- Find posted US education funding opportunities.
- Sort the results by closing date and flag unknown deadlines.
- List the eligibility checks a university should make before applying.

## Inputs and results

Use Grants.gov search2 with one short public topic. Optional after uses YYYY-MM-DD in UTC, today or later. Optional applicant is a short local description used to prompt manual review only. The request sends only the topic and fixed paging/status fields. Do not send proposal text. List official links, numbers, agencies and closing dates. Confirm current deadlines and applicant rules with the agency. The topical shortlist does not decide eligibility. No applications, saved searches or reminders.

## Local command

From the skill folder, save the following example as selected.json. Run `python3 -I -B scripts/run.py --check < selected.json`. The example performs a real public metadata check. Avoid repeated calls.

```json
{
  "topic": "education",
  "applicant": "university"
}
```

Use one UTF-8 JSON object up to 32 KiB. Topic values accept 3–75 characters and up to eight words. Queries are bounded to one page. An exact identifier or local check has no pagination. Exit 0 means processing completed, including possible empty or ambiguous results. Exit 2 with JSON means unverified. Check the supplied field names, network and source. A 404 may mean a different registry or a private record. Observe any provider hold and Retry-After before a future run. This tool makes at most one request and maintains no shared scheduler.

## Privacy and help

Only the described public fields go to the provider over HTTPS. Providers can observe network metadata. Keep result files private. Chat and file handling depend on your host. No built-in telemetry, credential storage or external writes. This optional Finder does not automatically connect to Study Ledger.

[Provider documentation](https://www.grants.gov/api/api-guide) · [Help desk](https://openscholarshipframework.org/help/)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
