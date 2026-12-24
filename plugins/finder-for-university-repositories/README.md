# Finder for University Repositories

An independent local beta by John Tordoff. Python 3.12 or later runs the MCP server over stdio with `python3 runtime.py`, using only the standard library. No account, keys, external packages or telemetry.

1. Run `find_repositories` with a name such as “Temple University”, a bare hostname such as `www.aiddata.org`, an exact source ID or a local Finder name such as `finder-for-mit-dspace`. Directory queries accept up to 300 characters. Omit URL schemes and paths. You can filter by two-letter country code. Check the repository and institution before choosing a source. Each page lists up to ten entries. Check `hasMore` before requesting another page. A `localFinder` value identifies the source package. It does not confirm installation or publication.
2. Use `university_search` with that source ID, public keywords up to 120 characters and a limit of one to three. With TUScholarShare, try source `S4306402624` and query “climate”.
3. If some matches cannot be verified, inspect `omittedCount` and `warnings`. A page with no verifiable matches returns an error when an index supplied records. A successful empty page means the index found no results.
4. Verify the exact returned ID with `university_record` and the same source. Cite the public record URL. Titles, dates and up to twelve names are metadata. A null `authorCount` means author information is unavailable. A count above the number shown means the list is incomplete. Confirm findings and usage rights separately.

Directory lookup stays on the local device. Research searches and record checks send the query or public ID and relevant source filter to OpenAlex or OpenAIRE Graph, or to UVA LibraData for that specific adapter. A service or client may keep logs. No files, deposits, sign-in, stored queries or individual tracking. Avoid private material. Stop on throttles or access challenges. No provider fallback. Data from separate MCP processes does not share an in-memory cooldown. Coordinate provider limits across clients.

## Install in Claude Code

Python 3.12 or newer is required.

```
/plugin install finder-for-university-repositories --marketplace Johnetordoff/osf-open
```

## Coverage and attribution

The 20 December 2026 directory contains 15,341 source entries. Of these, 8,373 are likely education-linked entries, including colleges, shared archives and research centers. Count sources separately from institutions. Two indexes can list one repository. Missing links, inactive records and incomplete coverage are possible. A directory hit does not prove institutional ownership or live access. The application never fetches a website supplied by a registry or caller.

- [OpenAlex sources](https://openalex.org/) filtered by repository type, CC0. Searches require a matching repository location. Public API limits apply.
- P. Manghi et al., [OpenAIRE Graph v12.0.0](https://doi.org/10.5281/zenodo.23496168), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Filtered to institutional sources and education-linked data repositories. Searches require an exact hostedBy key. On 24 December 2026 the live v4 API returned the expected record for the search and the record check that this Finder sends. The packaged server has not run against it yet.
- [ROR v2.17](https://doi.org/10.5281/zenodo.25205091), CC0. Education labels include exact identifier links and unambiguous name matches.
- Additional public entries from [Dataverse](https://dataverse.org/installations/), [DSpace](https://dspace.org/registry/), [APIs.io](https://apis.io/) and institutional pages. Supplement records retain individual sources in the project.
- The compilation normalizes fields, shortens labels, excludes unsafe links and includes manually reviewed profiles. Source terms remain in effect. MIT covers the code. No affiliation, public directory approval or platform compatibility implied.

[Source and validation notes](https://github.com/Johnetordoff/osf-open/tree/feature/university-repository-finders/university) · [Report an issue](https://github.com/Johnetordoff/osf-open/issues)

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
