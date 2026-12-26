# Finder for Missing Data & Code

Beta 0.1.4 · John Tordoff · Open Scholarship Framework

Compare selected DOI and GitHub records with a research availability statement. Flag missing identifiers, unresolved links and mismatched materials. File access and reproducibility remain unchecked.

## Try these tasks

- Turn my availability statement into a checklist of datasets, code and supplements.
- Show which repositories resolved and which need follow-up.
- Flag code links that point to a paper instead of a software record.
- Draft an unsent request for the missing environment file and code version.
- Compare the linked components with the supplement numbers in my draft.
- Build a replication handoff listing files and dependencies to verify.

## Reading the results

Use `python3 -I -B scripts/extract.py < passage.txt` to suggest DOI and GitHub candidates locally. It finds DOIs and GitHub addresses in selected UTF-8 text, including ones inside brackets, quotes or links. `other_links` counts web links it cannot read, such as a Zenodo record page. Open those yourself. Check punctuation, registry, exact spelling and public status before sending selected identifiers. Use a separate role for data, code or supplement. Add a slot with just the role for each missing ID. Inspect checklist, counts_by_position and related_materials. A hasPart relationship is a lead only. Separate metadata existence, access labels and actual file availability. Check versions, dependencies and instructions manually. Never execute downloaded code or claim reproducibility.

## Run locally

From this skill directory with Python 3.10 or later, save the array below in selected.json and run `python3 -I -B scripts/run.py --public < selected.json`. This triggers real provider lookups. Skip previously tested examples during hold periods.

```json
[
  {
    "source": "datacite",
    "id": "10.5061/dryad.tht76hdv9",
    "role": "data"
  },
  {
    "source": "github",
    "id": "numpy/numpy",
    "role": "code"
  },
  {
    "role": "supplement"
  }
]
```

Use a JSON array of 1–12 records up to 32 KiB. Select source crossref or datacite for plain public DOIs and HTTPS doi.org links. Select github with owner/repository for a public repository. Use role auto, paper, data, code, supplement, protocol, preprint, registration or report. Supplied roles describe intention. Source metadata remains separate. Unsupported IDs remain unresolved. Only exact lookups are supported. No pagination, crawling or automatic follow-up to linked works.

Exit 0 means all IDs matched metadata. Review the findings even then. Exit 1 indicates invalid input. Exit 2 with JSON means some positions remain unverified. Check holds for HTTP status and any Retry-After. A 404 may indicate a private record or another registry. A hold stops further lookups for that provider within the batch. No shared scheduler, persistent state or automatic retries. Avoid overlapping probes.

## Privacy and support

This optional Finder runs locally. Only selected identifiers go to the chosen registry over HTTPS. Providers receive network metadata. No keys, analytics, remote storage or repository writes. The host's handling of chat and files still applies. Keep outputs private.

[Crossref relationships](https://www.crossref.org/documentation/schema-library/markup-guide-metadata-segments/relationships/) · [DataCite](https://support.datacite.org/) · [GitHub](https://docs.github.com/en/rest/repos/repos#get-a-repository) · [Report an issue without sensitive material](https://github.com/Johnetordoff/osf-open/issues)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) No provider endorsement is implied.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
