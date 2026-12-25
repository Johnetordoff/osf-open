# R1 University Finders (187 products)

One independent Finder per R1 university on the 2025 Carnegie list. Each one searches the DataCite REST API for public DOIs whose creators or contributors list that university's ROR ID, and rejects any record that does not. This restores the per-campus affiliation matching of the ChatGPT campus routes in [analytics/finder_cases/campus.json](../analytics/finder_cases/campus.json), which is the single source for names, ROR IDs and known records.

## Build and offline verification

From the repository root, with Python 3.12+, choose a **new** output directory:

```sh
python3 -B r1/build.py --output dist/r1
python3 -B r1/build.py --output dist/r1-selected --campus finder-for-cornell-university --campus 187
python3 -B -m unittest discover -s r1
```

The build writes `plugins/finder-for-<school>/` for each campus plus `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`. Each package has the five read-only tools `r1_search`, `r1_record`, `r1_cite`, `r1_compare` and `r1_edit_draft`, starts with `python3 runtime.py`, uses only the Python standard library, shares `scripts/finders/finder_core.py` with the repository Finders and adds `scripts/finders/affiliation.py`.

Search text is sent as plain words and "exact phrases". DataCite reads a query as search syntax, so a pasted title such as `COVID-19: impact (2020)?` would otherwise name a field and a pattern. Titles leave out styling tags without a space in their place, so `Ca<sup>2+</sup>-dependent` reads `Ca2+-dependent`. A search asks DataCite only for the fields it shows, and leaves out abstracts and references.

Messages and warnings come in Arabic, Chinese, English, French, Russian and Spanish through the `language` argument of every tool. The sentences are in [finder_text.py](../scripts/finders/finder_text.py). They were drafted with AI and have not been reviewed by native speakers.

The offline tests stub the network and cover, for all 187 campuses: the search request carries that campus's ROR ID, its known record is accepted, a different campus's record is omitted from search and refused on lookup, and creator or contributor affiliations both count. They also check unpublished records, non-ROR identifiers, mismatched DOIs, an all-omitted page versus a genuinely empty one, zero requests for private or malformed input, and that three generated packages start and list their tools over stdio. All 187 packages pass `claude plugin validate`.

## Checked live

On 24 and 25 December 2026, each of the 187 packages found its known record with a live DataCite search, and an exact lookup returned the same record with the university's ROR ID. 167 passed in [one run](https://github.com/Johnetordoff/osf-open/actions/runs/51688820817) and 20 in runs of their own: [001](https://github.com/Johnetordoff/osf-open/actions/runs/51692819386), [067](https://github.com/Johnetordoff/osf-open/actions/runs/51692853926), [069](https://github.com/Johnetordoff/osf-open/actions/runs/51708066250), [079](https://github.com/Johnetordoff/osf-open/actions/runs/51708149512), [086](https://github.com/Johnetordoff/osf-open/actions/runs/51708192945), [087](https://github.com/Johnetordoff/osf-open/actions/runs/51708226408), [148](https://github.com/Johnetordoff/osf-open/actions/runs/51708272192), [149](https://github.com/Johnetordoff/osf-open/actions/runs/51708363156), [150](https://github.com/Johnetordoff/osf-open/actions/runs/51708441087), [151](https://github.com/Johnetordoff/osf-open/actions/runs/51708507181), [152](https://github.com/Johnetordoff/osf-open/actions/runs/51708566942), [153](https://github.com/Johnetordoff/osf-open/actions/runs/51708614689), [154](https://github.com/Johnetordoff/osf-open/actions/runs/51708694516), [155](https://github.com/Johnetordoff/osf-open/actions/runs/51708742758), [156](https://github.com/Johnetordoff/osf-open/actions/runs/51708812193), [157](https://github.com/Johnetordoff/osf-open/actions/runs/51708859551), [178](https://github.com/Johnetordoff/osf-open/actions/runs/51709849248), [184](https://github.com/Johnetordoff/osf-open/actions/runs/51709019866), [185](https://github.com/Johnetordoff/osf-open/actions/runs/51709919858), [186](https://github.com/Johnetordoff/osf-open/actions/runs/51710002106).

DataCite was slow that night. Some answers took more than 20 seconds, ten single runs got no answer within the 30 seconds that a package waits, and two runs met a request to pause. A pass says that the package worked then, not that DataCite always answers in time.

Schools with two IDs: IU Indianapolis and CU Denver/Anschutz list a second official ROR ID in `r1/extra-ror.json`, taken from the hosted R1 campus plugins. Records with either ID verify. DataCite's filter reads one ID, so these two searches name both IDs in the query, which DataCite describes as slower than the filter. `standalone-037` and `standalone-115` check them, and both passed.

To check again, run the [live check](../analytics/finder_cases/README.md) from `main` with the target `standalone`, or `standalone-019` for one campus. The parameters follow [DataCite's documentation](https://support.datacite.org/reference/get_dois) and its [public source code](https://github.com/datacite/lupo).

## Not yet verified

- **Release gate:** packages use the shared draft artwork, have no install line in their README and have not passed [analytics/RELEASE_GATE.md](../analytics/RELEASE_GATE.md). A candidate is not a release.
- **Coverage:** many records carry no ROR ID, so an empty result does not mean a university has no research on a topic.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
