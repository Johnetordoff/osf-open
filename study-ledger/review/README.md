# Study Ledger Review

[Open the review workspace](https://study-ledger-research.pages.dev/review) · [Try a public comparison](https://study-ledger-research.pages.dev/example) · [Sample batch](clients/cases.json)

Select **Try sample excerpts** and **Run review** to see a priority swap, 15 fewer observations and a change of statistical method. These examples are synthetic. **Use a public example** loads a pair of OSF IDs and its Crossref DOI instead. Inspect each citation. The public example includes truncated registration answers. Incomplete abstracts often leave fields unresolved.

## Publishing gateway

Use **Choose a publishing destination** on the review page or **Prepare for this study** under a completed review. Each completed case has an independent selection and draft. In a local batch, the optional `gateway` field takes a directory ID. Blocked and failed comparisons stay on hold. Selections and drafts stay out of review lookups, printouts and reports.

The independent six-language page is at `/review/publish` after deployment. A fragment such as `#034` selects a campus and `#034-cc9835b1f040` selects a specific directory entry. The browser does not send the fragment to the server. Do not put research data or credentials in a URL. Open a guide to check acceptance, the exact collection and fees before signing in with the institution.

**Save destination file** exports a portable JSON record with only `format` and `gateway`. Load it in a different study or use the [local command](clients/USAGE.md). **Preview draft** displays metadata and the chosen destination after the author confirms their review. **Download private draft** saves those details as local JSON. The draft is for manual entry and review. Saving a project, closing a page or resetting a review clears unsaved drafts. No file or draft upload, account grant, fee payment or status verification is performed.

From `study-ledger` run `python3 review/build_gateway.py > Publishing-Gateway.html` to create a self-contained page. The [directory and attribution](INSTITUTIONS.md) and offline page also ship in new companion builds. Prior releases and the five read-only tools remain unchanged.

## Evidence rules

* The hosted five-tool server adds an outcome, sample and method screen to explicitly linked comparisons. The registration and exact preprint version must agree with the returned records. Withdrawn and unlinked pairs have no interval or study-level screen.
* English extraction recognizes labeled primary and secondary outcomes, possible priority moves, unambiguous counts and named statistical methods. Different wording can represent synonyms, legitimate changes or different units. A similar method name does not establish the same covariates or statistical model. Check the full text and any amendments. Dates establish posting order only.
* Paste excerpts for private local analysis. Each side replaces that public excerpt, and explicit values override extraction for an individual field. Provide field or page locators. Compare like populations. Inputs accept Unicode and bidirectional text. Interface controls are available in English and Spanish. Machine-generated observations and downloaded reports use English.
* Public references include figshare:35443633.v2, dataverse:10.7910/DVN/RV80FW, zenodo:10916799, doi:10.5281/zenodo.10916799 (DataCite) and crossref:10.31235/osf.io/kqxy8_v1. Use the exact reference from Finder and supply an expected DOI or default to the preprint DOI. For a denied Zenodo API request an independently verified DataCite record may be credited. Provider status and public indexing vary. A match confirms only an identifier.
* Reports contain evidence excerpts, versioned links and per-row limitations. Save HTML for printing or JSON for analysis. These are screening reports, never findings of research misconduct. Review and redact before sending. The service sees only IDs you enter for public lookups. Do not put private data in ID fields. Automatic collection of PDFs and paid model requests are disabled.

## Batches

Supply 1–50 cases as a local JSON array up to 2 MB. The optional fields are label, registration and preprint (together), plan and report (each accepts text, source, primary, secondary, sample, analysis), doi, and finders (up to five strings). Lookups run sequentially. Identical references reuse a result in this batch. Per-row errors stay visible. The public service has a shared limit of 15 operations per minute per worker instance. If throttled, review the marked rows and rerun outstanding cases after the provider's hold. The local command reads public metadata directly without the hosted worker.

From the study-ledger directory with Node.js 24, run

```sh
node review/cli.mjs review/clients/cases.json > review.html
node review/cli.mjs review/clients/cases.json --json > review.json
node --test review/*.test.mjs chatgpt/worker.test.mjs
python3 ../scripts/build_worker.py --study-ledger && node chatgpt/pages.mjs
```

The plugins for Claude and Codex ship the same report as Python, with no Node.js:

```sh
PYTHONPATH=. python3 -B review/review.py review/clients/cases.json > review.html
```

Edit `review.py`, `screening.py`, `records.py` and `report.py` here, then run `python3 scripts/sync_finders.py`. `tests/test_review_report.py` checks that both versions give the same report.

The CLI returns status 1 for lookup errors or incomplete repository checks, 2 for invalid files. For explicit public checks see live-finder.mjs and [client builds](clients/README.md). Anonymous requests cannot establish individual usage.

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework. We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/).
