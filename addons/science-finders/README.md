# Public science institution Finders — prototype wave 1

Independent Open Scholarship tools; not endorsed by NASA, USGS, DOE, or any
other institution. Do not publish or register these as approved listings. The
read-only local prototypes share one Python 3.12+ stdio implementation that
uses only the standard library, adapted from the existing Finder transport. Each launches separately and
exposes only its own search and precise-record tools.

## Local development

From this directory:

```sh
python3 -B -m unittest discover
python3 finder.py earthdata
python3 finder.py sciencebase
python3 finder.py osti
```

MCP clients can set command to `python3`, arguments to the absolute path of
`finder.py` and one profile key. Source-only preview, not a release package.
The search takes public keywords, 5 or 10 results, page 1–25. Exact records
require the returned repository ID (not a URL); the result checks identity.
All network requests are GET, to a fixed source origin only. No downloads,
credentials, redirects, writes, search persistence, or analytics are included.
Metadata-only result does not establish open data or full-text rights; license
and access are unknown unless independently verified. The basic cooldown is
process-local: a coordinated operator must honor the shared/provider cooldown
across restarts and clients; do not rotate clients or restart to evade quotas.

| Profile | Source and identity | API documentation | Status |
| --- | --- | --- | --- |
| earthdata | CMR collection concept ID | https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html | Offline prototype |
| sciencebase | ScienceBase item ID | https://www.usgs.gov/sciencebase-instructions-and-documentation/search-queries and https://www.usgs.gov/sciencebase-instructions-and-documentation/api-and-web-services | Offline prototype |
| osti | OSTI bibliographic ID | https://www.osti.gov/api/v1/docs | Offline prototype |

## Try a search and verify its source

Use public terms only. The examples below show tool arguments. Each exact
lookup uses the ID from its own search result.

| Source | Discovery | Follow-up |
| --- | --- | --- |
| NASA Earthdata | `earthdata_search` with `{"query":"sea ice","limit":5,"page":1}` | Call `earthdata_record` with `id` and compare the concept ID, provider and dataset version. |
| USGS ScienceBase | `sciencebase_search` with `{"query":"streamflow","limit":5,"page":1}` | Call `sciencebase_record` with `id` and check the item title and canonical link. |
| DOE OSTI | `osti_search` with `{"query":"photovoltaic","limit":5,"page":1}` | Call `osti_record` with `id` and check the DOI, publication date and author coverage. |

Keep the same query and limit when following `nextPage`. It marks another
page worth trying when a provider fills the page. The provider may have no
further matches. `count` covers usable records only. `omittedCount` and
`warnings` flag duplicates or rows that could not be verified. A wholly
unverifiable page returns an error. A genuinely empty page returns zero.

OSTI displays up to 30 authors. `authorsPartial` is true if names were
omitted and null when the provider supplied no list. Check the original
record before citing. Keep unknown DOI and license fields unknown.

The local process spaces ordinary requests by at least 1.1 seconds and
serializes up to four pending calls. A 429 or 503 stops queued requests
and starts a cooldown of at least one hour, extended for repeated throttles
or a longer provider deadline. No automatic retry occurs. The error reports
the remaining wait in seconds. Keep the shared operator cooldown in force.

## Qualification gate / next safe probe

Live public JSON direct access was not available through the research retrieval
tool in this working session. Docs and public record references are not live
adapter tests. The following IDs are documented public examples, not results
returned by the prototype:

- NASA: C1214470488-ASF (SENTINEL-1A_SLC; example in
  https://graphql.earthdata.nasa.gov/docs/introduction/introduction/).
- ScienceBase: 58f7fadae4b0b7ea5451fc5c (example in USGS API documentation).
- OSTI: 1846021 (Photovoltaic Data Acquisition (PVDAQ) Public Datasets;
  https://www.osti.gov/biblio/1846021).

One eligible exact read for each, then a bounded search and exact round trip
under the shared cooldown and official terms. Verify title, ID, citation URL,
version and license/access status where reported. Record safe UTC outcome; stop
on 429 and honor Retry-After. Air-gapped tests use synthetic fixtures. Do not
claim release readiness until native client workflows, privacy, per-platform
analytics gate, directory dedupe and publication review are checked. See
../../analytics/RELEASE_GATE.md. No remote routes or release changes yet.

## Owner priority queue (first wave)

The order below takes precedence over new university Finder expansion; existing
maintenance, approvals, cooldowns and QA continue. Never create redundant
plugins for a shared catalog without distinct source scoping and useful
capabilities.

| Order | Source | Approach | Qualification |
| ---: | --- | --- | --- |
| 1 | NASA Earthdata | CMR public collection search and exact lookup | Prototype code; live pending |
| 2 | USGS ScienceBase | REST public item search and exact lookup | Prototype code; live pending |
| 3 | DOE OSTI | REST records, DOI and author citation metadata | Prototype code; live pending |
| 4 | Smithsonian Institution | Open Access API / CC0 metadata; key or official public dataset route | Official docs found; key/route unresolved |
| 5 | Francis Crick Institute | Figshare tenant search and exact institution scope | Partner directory; scope proof required |
| 6 | Janelia Research Campus | Figshare tenant search, scientific tool/dataset metadata | Open science page and partner directory; scope proof required |
| 7 | USDA Ag Data Commons | Figshare institution-scoped agricultural datasets | Repository verified; tenant proof required |
| 8 | Max Planck institutes | MPG.PuRe public metadata API; validate organization units and exact record scope | Docs found; API schema/rights/organization ID pending |
| 9 | Research councils | UKRI GTR v3, NSF awards, NIH RePORTER; then international funders via ROR/re3data | Docs found; country-by-country census and API tests pending |
| 10 | Scientific societies | Reconcile Figshare society repositories (ACS, Royal Society, Geological Society of America, Microbiology Society) | Tenant identity and distinct workflow pending |
| 11 | National labs | OSTI research_org scoping and separate repository leads; start with national lab names from DOE public records | Verify each lab's exact identifier and provenance; avoid duplicate OSTI apps |
| 12 | Global coverage | OpenDOAR, re3data, ROR, OpenAIRE and official directories; canonicalize operator, source, tenant, identifier | Continuous discovery and dedupe |

Evidence and scope:
- Smithsonian developer tools: https://www.si.edu/openaccess/devtools
- Figshare partner directory: https://info.figshare.com/working-with/
- Figshare public article filters: https://docs.figshare.com/old_docs/api/articles/
- Janelia Open Science: https://www.janelia.org/open-science/overview
- USDA: https://www.nal.usda.gov/services/agdatacommons
- MPG.PuRe: https://pure.mpg.de/rest/swagger-ui/index.html
- UKRI GTR: https://gtr.ukri.org/find-research-and-innovation/accessing-the-gtr-api
- NSF: https://www.nsf.gov/digital/developer
- NIH: https://api.reporter.nih.gov/
- ROR: https://ror.org/; re3data API: https://www.re3data.org/api/doc/
- OpenDOAR: https://www.jisc.ac.uk/opendoar; OpenAIRE: https://provide.openaire.eu/

No institute-specific credentials, restricted access, personal data, provider
data writes, publication, new spending, or official endorsement.


## Wave 2 — eight additional, source-specific prototypes

These are independent tool scopes sharing the transport, not official institution
apps. The fixture tests exercise adapters and local stdio discovery; they are not
evidence that an upstream server or a ChatGPT listing is operational.

| Scope | Initial public coverage | Discovery and record limitations |
| --- | --- | --- |
| `epa` | [EPA TRI facility directory](https://data.epa.gov/) | Facility-name search and exact TRI ID; no chemical quantities, discharge estimates or risk conclusions. |
| `noaa` | [NOAA CO-OPS metadata](https://api.tidesandcurrents.noaa.gov/mdapi/prod/) | Water-level station name/state/ID and exact station metadata; no measurements yet. |
| `blm` | [BLM National GIS](https://www.blm.gov/services/geospatial/GISData) | Search national catalog folder names; list folder services, look up exact service metadata. No GIS feature export. Uses the migrated national endpoint, not legacy ArcGIS. |
| `bls` | [BLS Public Data API v2](https://www.bls.gov/developers/api_signature_v2.htm) | Survey catalog search, survey metadata and up to 12 published observations for supplied series ID. Units, seasonal adjustment and conclusions are not inferred. |
| `smithsonian` | [Smithsonian research data](https://smithsonian.figshare.com/ResearchData) through DataCite | DOI scope 10.25573/data.*, findable metadata only. Distinct from keyed Open Access collections API. |
| `crick` | Crick Figshare through DataCite | DOI scope 10.25418/crick.*, exact repository host. |
| `janelia` | Janelia Figshare through DataCite | DOI scope 10.25378/janelia.*, exact repository host. |
| `usda` | USDA Ag Data Commons through DataCite | DOI scope 10.15482/usda.adc/*, exact repository host. |

Run `python3 -B -m unittest discover` in this directory (34 tests, most repeated for each profile).
NOAA station, BLM folder and BLS survey searches filter a directory locally.
Each removes duplicate and unusable entries before matching and pagination,
reports their count in `skippedCatalogCount`, and supplies `nextPage` only
when additional matches exist within the page limit. Other searches use the
provider's page boundaries, even when some results are omitted.
All eight require live schema/identity verification; shared DataCite calls must
be staggered under the existing upstream cooldown. No additional paid resources.
Native end-to-end, review, remote distinct privacy-preserving analytics and
approval submission remain separate gates.

### Next agency dataset scopes (discovery queue, not implemented)

EPA: AQS air quality, NEI emissions, EJScreen where available, ECHO,
Water Quality Portal, SDWIS, Superfund, RCRAInfo, greenhouse gas inventory.
NOAA: NCEI climate/weather/ocean archives and Search Service, CO-OPS
observations, NDBC buoys, ERDDAP, Fisheries datasets, public weather data.
BLM: national programs, cadastral PLSS, National Landscape,
land use and wildfire GIS, other official catalog endpoints.
BLS: CPI/PPI, employment and unemployment, occupational wages, productivity,
employment projections, consumer expenditures and time use; use official series
identifiers, documented time series access limits and publication metadata.
Verify current endpoint, terms, identity, query bounds and coverage before
implementing each sub-source. Not every agency dataset is open or accessible by API.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
