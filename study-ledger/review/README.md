# Study Ledger Review

[Open the review workspace](https://study-ledger-research.pages.dev/review) · [Try a public comparison](https://study-ledger-research.pages.dev/example) · [Sample batch](clients/cases.json)

Select **Try sample excerpts** and **Run review** to see a priority swap, 15 fewer observations and a change of statistical method. These examples are synthetic. **Use a public example** loads a pair of OSF IDs and its Crossref DOI instead. Inspect each citation. The public example includes truncated registration answers. Incomplete abstracts often leave fields unresolved.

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
node chatgpt/build.mjs && node chatgpt/pages.mjs
```

The CLI returns status 1 for lookup errors or incomplete repository checks, 2 for invalid files. For explicit public checks see live-finder.mjs and [client builds](clients/README.md). Anonymous requests cannot establish individual usage.

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework. We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/).
