# Check references before submission

**Beta 0.1.4 · John Tordoff · Open Scholarship Framework**

Give the checker 1–50 public DOI strings or HTTPS doi.org links. Keep the same order as your references. Use null as a placeholder for a reference with no DOI. The script accepts a conservative subset of ASCII DOIs. Use plain identifiers without surrounding text, query strings or fragments. Repeated identifiers use one request. There is no title search, pagination, private record access or publishing.

## Example

From the check-notices directory with Python 3.10+ and internet access, run

```sh
printf '%s\n' '["10.1088/1361-6595/aaebdb","10.1088/1361-6595/ab245f",null]' | python3 -I -B scripts/check.py --public-dois
```

The example pairs an article and its erratum. The last position deliberately remains unverified. Use the first two entries alone for a complete pair.

| Task | Where to look |
| --- | --- |
| Find changes affecting a paper | Check received for links, types, dates and source attribution. |
| Identify a notice in your bibliography | Check updates for the paper the notice is about. |
| Read corrected results | Open the linked correction and compare the exact finding with your draft. |
| Review a retraction | Read the notice before relying on the article. Keep distinct notices visible. |
| Identify gaps | Review unverified, manual-review and the hold field. |
| Carry findings into Study Ledger | Copy selected public links and your interpretation into your own notes manually. |

## Reading results

A completed request is a metadata check. Status no-linked-notice only describes this Crossref record when checked. Crossref combines publisher and Retraction Watch data. Corrections and expressions of concern have incomplete coverage. A withdrawn item or a notice warrants reading the source. Conflicting records, unknown types and missing links warrant manual review. No automated decision on validity or ethics is made.

Exit 0 indicates all positions processed, including flagged works. Exit 2 with JSON means at least one unverified entry. For unsupported inputs verify identifiers locally. A 404 may mean a DOI is outside Crossref. A 429, 503, redirect, access denial or network error stops further lookups in that batch. Honor any Retry-After, existing provider holds and local limits before a later attempt. The CLI has no shared or persistent scheduler. Do not run concurrent batches. Check provider availability manually if needed.

## Privacy and help

Only selected DOI identifiers are sent to the Crossref works API. Crossref can observe these requests and ordinary network metadata. Local JSON output includes titles and identifiers. Keep it private if it reveals your reading list. The checker has no account, analytics, credential requirement, remote storage or repository write path. The host's own handling of your chat and files still applies.

[Crossref and Retraction Watch coverage](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) · [Report a problem without private material](https://github.com/Johnetordoff/osf-open/issues)

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework.

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/) Crossref and Retraction Watch are sources and do not sponsor this plugin.

[العربية · 简体中文 · English · Français · Русский · Español](six-languages.md)
