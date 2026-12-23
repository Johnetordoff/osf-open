# Finder for Reuse Rights

Beta 0.1.4 · John Tordoff · Open Scholarship Framework

Review license evidence for publications, datasets and software. Flag figure credits and version limits. Produce conditional attribution drafts without granting legal clearance.

## Try these tasks

- Find license evidence for the version of record and draft a credit.
- Flag figures that need a separate credit-line check.
- Separate text-mining permissions from article reuse terms.
- Compare dataset licenses before I share a teaching notebook.
- Flag noncommercial and no-derivatives terms for review.
- List software license and dependency checks for my publication.

## Reading the results

Select part whole, figure, table, file or excerpt and purpose review, share, commercial or adapt. Match each term_index to record.terms, starting at one. Check the exact item and date. vor indicates the version of record, am the accepted manuscript and tdm text and data mining. Separate mining and general reuse. Never inherit a parent's terms for its parts. Inspect third-party credits, exclusions and incomplete creator lists. A component with its own DOI may be checked separately. Verify GitHub license files at the exact commit. Keep credits conditional. Free access cannot establish permission. No legal clearance or outreach.

## Run locally

From this skill directory with Python 3.10 or later, save the array below in selected.json and run `python3 -I -B scripts/run.py --public < selected.json`. This triggers real provider lookups. Skip previously tested examples during hold periods.

```json
[
  {
    "source": "crossref",
    "id": "10.1371/journal.pone.0000308",
    "role": "paper",
    "purpose": "share"
  },
  {
    "source": "crossref",
    "id": "10.1371/journal.pone.0000308",
    "role": "paper",
    "part": "figure",
    "purpose": "adapt"
  },
  {
    "source": "github",
    "id": "psf/requests",
    "role": "code"
  }
]
```

Use a JSON array of 1–12 records up to 32 KiB. Select source crossref or datacite for plain public DOIs and HTTPS doi.org links. Select github with owner/repository for a public repository. Use role auto, paper, data, code, supplement, protocol, preprint, registration or report. Supplied roles describe intention. Source metadata remains separate. Unsupported IDs remain unresolved. Only exact lookups are supported. No pagination, crawling or automatic follow-up to linked works.

Exit 0 means all IDs matched metadata. Review the findings even then. Exit 1 indicates invalid input. Exit 2 with JSON means some positions remain unverified. Check holds for HTTP status and any Retry-After. A 404 may indicate a private record or another registry. A hold stops further lookups for that provider within the batch. No shared scheduler, persistent state or automatic retries. Avoid overlapping probes.

## Privacy and support

This optional Finder runs locally. Only selected identifiers go to the chosen registry over HTTPS. Providers receive network metadata. No keys, analytics, remote storage or repository writes. The host's handling of chat and files still applies. Keep outputs private. Transfer selected public evidence manually to Study Ledger if desired.

[Crossref relationships](https://www.crossref.org/documentation/schema-library/markup-guide-metadata-segments/relationships/) · [DataCite](https://support.datacite.org/) · [GitHub](https://docs.github.com/en/rest/repos/repos#get-a-repository) · [Creative Commons](https://creativecommons.org/share-your-work/cclicenses/) · [Report an issue without sensitive material](https://github.com/Johnetordoff/osf-open/issues)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
