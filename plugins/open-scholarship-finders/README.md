# Open Scholarship Finders

Open Scholarship Finders is an independent, read-only guide to discovering and evaluating public research evidence in Claude. This proposed directory edition, 0.4.4, is intentionally smaller than 0.4.3. It contains nineteen human-readable research workflows, each with its own use-case list, plus compact named examples rather than executable programs or routing databases. It helps readers distinguish evidence from inference, preserve identifiers in citations and understand the limits of search results. No account or API key is necessary for the included guidance.

## Install

This edition is made for Anthropic's plugin directory. Install from there when it is listed. The separate marketplace edition 0.3.11 uses scripts; install only one because both share the plugin identifier. Public lookups need Claude's web fetch or web search enabled. Normal permissions and platform policies apply; the plugin provides no client, connector, or credentials.

## Try it

> Find public Zenodo datasets on coral bleaching with DOI and license evidence.

> Verify arXiv 1706.03762 and draft a citation.

> Find the Second Circuit's official opinion source and access information.

> Compare an OSF registration and its journal report.

> Check the license for a public dataset.

> Draft a research handover checklist from the facts I provide.

## Included use cases and workflows

| Skill | Purpose |
| --- | --- |
| find-research | Find or verify public scholarly records by topic, repository, institution, title or identifier; cite and compare the records. |
| review-osf-study | Compare a public Open Science Framework registration or project with its published report; identify documented differences. |
| check-retractions | Check public DOI records for retractions, corrections, expressions of concern and other editorial updates. |
| check-reuse-rights | Locate license evidence for public papers, figures, datasets or software and explain what it appears to allow. |
| check-data-and-code | Check the availability of public data, code and supplements promised by a published study. |
| find-replications | Identify public published studies that may replicate a specific study or research result. |
| find-null-results | Find public papers reporting null, negative or inconclusive findings on a research question. |
| link-related-studies | Identify documented links between preprints, articles, datasets, protocols and registrations. |
| compare-funders-and-disclosures | Compare funding and affiliation statements in public research documents without inferring undisclosed relationships. |
| review-published-paper | Critically assess a public completed journal publication: methods, sample, uncertainty and support for its claims. |
| trace-us-funding | Find public evidence of U.S. research awards, paper funding or repositories supported by public agencies. |
| translate-paper | Translate a public scientific paper or an explicitly provided public excerpt when reuse rights permit, preserving technical meaning. |
| find-grants | Identify publicly listed federal research grant opportunities and official eligibility and deadline information. |
| plan-research-handover | Draft a research handover checklist from minimal facts the user explicitly types, without accessing or moving files. |
| prepare-archive-deposit | Draft public research metadata and a deposit checklist for a user-managed Internet Archive deposit; no file handling or upload. |
| preview-osf-edits | Produce an in-chat before-and-after draft for public OSF metadata; never change OSF or local files. |
| find-institute-data | Locate public research record metadata from specified institutes and portals; do not retrieve participant-level data. |
| find-court-sources | Identify official U.S. court opinion sources and explain public access and coverage; not individualized legal advice. |
| find-slavery-records | Locate and interpret publicly available historical U.S. slavery records without profiling living individuals. |

## Scope and limitations

This edition retains names from the former 715 repository entries, 187 university entries, 635 funded repository entries, 54 funding portals and 277 court entries as illustrative search targets. It includes selected agency examples rather than the full 1,410-agency routing catalog. It omits API routes, registry identifiers, separate multilingual reference tables and executable catalogs. It does not promise exact API routing, comprehensive repository coverage, or offline directory searches. Named independent public sources are suggestions for ordinary research only; use them when the user asks and the platform permits. It cannot act as an authorized account, sign in, make a payment, run research code, download datasets, read user files, or submit records. Deposit, record-editing and handover skills are in-chat drafts only. They do not handle files or change services.

For all workflows, use the user's requested language and preserve original identifiers, names, numbers, dates and evidence links. Source notices, rights and funding can change. Verify important decisions against authoritative sources and consult qualified experts for legal, clinical or other high-stakes interpretations. An unsuccessful search is not proof that a record is absent. A preprint is not proof of an established result. No institution or repository named here sponsors or endorses this plugin.

## Privacy and support

Only explicit public research terms or identifiers needed for the requested search should be used with Claude's normal web tools; the search service and public websites may process or retain requests under their own terms. The plugin has no telemetry, remote server, credentials, background activity or independent data retention. It does not inspect memory, chat history, or uploaded files. Do not supply private or sensitive details. See the [edition privacy notice](PRIVACY.md), [project privacy policy](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md) and the [project terms](https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/TERMS.md).

## If something goes wrong

| What you see | What to do |
| --- | --- |
| No records | Clarify the identifier and distinguish no matches from inaccessible sources. |
| Access restricted | Stop and report unchecked sources. |
| Rate limit | Respect the source’s requested waiting period. |

Report reproducible issues without private data at the [support issue tracker](https://github.com/Johnetordoff/osf-open/issues). Follow the [security policy](https://github.com/Johnetordoff/osf-open/blob/main/SECURITY.md) for vulnerabilities. Guides use the [MIT license](LICENSE); external sources retain their rights.

Independently maintained by John Tordoff.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
