# European Finder localization pilot — development version 0.1.2

Ten independent repository-scoped read-only MCP stdio candidates; Python 3.10+ standard library, no API keys or paid dependencies. Owner issue #95. No university affiliation implied.

## Reproduce
```sh
python3 european-finders/test_runtime.py
python3 european-finders/build.py /tmp/eu-finder-011
python3 european-finders/live_qa.py --packages /tmp/eu-finder-011 --db /tmp/eu-finder-qa.sqlite --output /tmp/direct-qa.json
python3 european-finders/live_index_qa.py --packages /tmp/eu-finder-011 --db /tmp/eu-finder-qa.sqlite --output /tmp/index-qa.json
```
Use a fresh output directory. Run once per eligible provider window. Offline fixtures need no network. The runtime caps output and response size, refuses redirects and private-looking queries, preserves original citation metadata, and never downloads files or writes to providers. Localized interface strings and keyword queries are tested, not translations of original papers; language coverage is not a guarantee of corpus coverage.

## Verified live QA, 2026-12-20
These checks used version 0.1.1. Version 0.1.2 only changes guides, listings and tool descriptions. See qa-direct-011.json and qa-index.json. Across the ten generated candidates, 23/23 planned locale searches returned matches and 10/10 exact record lookups matched, in five direct and five indexed providers. Helsinki recovered after the 503 cooldown: Finnish, Swedish, English and exact direct record. The five index-backed candidates (UvA-DARE, heiDOK, AIR/IRIS, Leiden, and TARA) support broader, repository-scoped keyword search rather than a one-page OAI filter. Exact index record ID, title and originating institutional link match. Source identity and institutional landing link are checked; OpenAIRE index metadata is CC BY and is not proof of the current direct repository version or comprehensive repository contents. Trinity direct HTTP 403 remains on hold; no direct retry or bypass. Its independent public OpenAIRE source returns Irish and English results.

OpenAIRE public API documentation: https://graph.openaire.eu/docs/11.3.0/apis/graph-api/research-products/filtering/ . The shared device-local limiter caps anonymous index requests at 30/hour and spaces calls by two seconds, below the published anonymous limit, and honors provider backoff. Respect provider authorizations, 429/503 and direct 403 holds. Direct metadata verification is still a separate operation from index verification; no inference of full-text availability.

## Metrics
Local SQLite opted-in QA counters observed actual operations for every candidate. Latest successful live pass contains 33 successful search/record calls (23 locale searches plus 10 exacts). Prior attempts include intentional privacy fixture rejections, 503 and held direct-provider access; do not treat those as successes. Metrics are disabled by default; explicit opt-in, aggregate counts by day/provider/operation/locale/outcome/latency bucket/traffic, expire after 35 days, no query strings, IDs, IPs or user identity. No database or raw telemetry committed. These are local, real-call QA measurements, not live native ChatGPT analytics or unique-user counts. Production dashboard integration and signed native receipt/consent checks are unverified.

## Public release gate
DEVELOPMENT ONLY. Before publication verify approved artwork, independent native-language review, native connector search+record calls, actual production analytics including privacy/consent/retention and exclusion of QA/bots/owner tests, support/privacy/terms URLs, and publisher approval. Do not claim public directory release based on merging source code. Historical 0.1.0 receipts preserved separately.

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
