# 042 · Lehigh University

**Blocked: needs permission.** No keyword search for programs is documented, and the site answered our one request with HTTP 429. No tool was built.

## What failed

- **20 December 2026, 06:35:13 UTC: nothing in an index.** OpenAIRE, an outside index of repositories, returned no records for this one ([run 50591840344](https://github.com/Johnetordoff/osf-open/actions/runs/50591840344)). That says nothing about the repository itself.
- **20 December 2026, 06:37:33 UTC: throttled or challenged.** `GET https://preserve.lehigh.edu/do/oai/?verb=ListRecords&metadataPrefix=oai_dc` answered HTTP 429 after 377 ms ([run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). The log kept neither headers nor body. The log does not print the address. [The script](https://github.com/Johnetordoff/osf-open/blob/59a4844489bc993d5b90f199d60f4c5c838ae639/institutional-finders/r1_openaire_probe.py) builds it. It ran on a GitHub cloud machine and named itself `IndependentResearchFinderQA/0.1`.

## Root cause

Not known. The site refused our only request there, and the log kept neither headers nor body. The library's check for robots is one candidate, although by default it sends visitors to another page and uses 429 only if it is set to show the check in place. A limit on the shared cloud address is another. The address was also out of date: `/do/oai/` belongs to Digital Commons, which Lehigh left in 2020.

Confidence: low. To confirm: The library's answer, or the headers and body of a refusal.

## Correction

Stop using `/do/oai/` and send nothing more for now. Ask Lehigh Libraries for the current harvesting address and for permission. With both, records can be listed and read by ID. A keyword search would still be missing, so a tool would have to filter what it lists.

**Next step:** Ask Lehigh Libraries, preserve@lehigh.edu ([contact](https://preserve.lehigh.edu/contact-support)), for the current harvesting address, for permission to use it, and what sent the 429 of 20 December.

## Live check

Not run. There is no supported search to test.

Known public records:

- [Metered Formaldehyde in Resole Resin](https://preserve.lehigh.edu/lehigh-scholarship/graduate-publications-theses-dissertations/theses-dissertations/metered) (`oai:preserve.lehigh.edu:node-506031`)
- [Design of HPS bridge girders with tubular flanges](https://preserve.lehigh.edu/lehigh-scholarship/graduate-publications-theses-dissertations/theses-dissertations/design-hps) (`oai:preserve.lehigh.edu:node-3010`)
- [Adaptive Structural Health Monitoring Framework for Bridges using Vehicle-Carried Sensors](https://preserve.lehigh.edu/lehigh-scholarship/graduate-publications-theses-dissertations/theses-dissertations/adaptive-1) (`oai:preserve.lehigh.edu:node-6665`)

## Repository and search

| | |
| --- | --- |
| Official repository | [The Lehigh Preserve (site title: The Preserve: Lehigh Library Digital Collections)](https://preserve.lehigh.edu) ([official](https://library.lehigh.edu/about/policies-guidelines/lehigh-preserve-repository-policy)) |
| Software | Islandora 2 on Drupal. The exact version is not known. ([official](https://github.com/lehigh-university-libraries/blog/blob/b6069f43776f0fb4a68f34b3fbd6cae27b6ce89d/posts/2024/10/23/turnstile.md)) |
| Search | `GET https://preserve.lehigh.edu/oai/request?verb=ListRecords&metadataPrefix=oai_dc` ([usual for this software, not confirmed here](https://islandora.github.io/documentation/user-documentation/metadata-harvesting)) |
| Pages and total | follow resumptionToken; no page number or size. Total: completeListSize on the resumptionToken. |
| Exact record | `https://preserve.lehigh.edu/oai/request?verb=GetRecord&metadataPrefix=oai_dc&identifier=oai:preserve.lehigh.edu:node-{number}` ([outside source](https://openalex.org/W7214129874)) |
| Public page | `https://preserve.lehigh.edu/node/{number}` ([its public source code](https://github.com/lehigh-university-libraries/lehigh_islandora/blob/7b089152755d89a3d79cf7560659659764ed6730/src/EventSubscriber/CacheNodeCanonical.php)) |
| Sign-in | none for harvesting by default in this software, not confirmed here |

- This lists records; it is not a keyword search. No documented keyword search was found. The path is Islandora's default and unconfirmed here. COAR lists /lehigh-scholarship/oai instead and marks it offline ([entry](https://ird.coar-repositories.org/systems/2c8a9192-0dc6-40e2-bba2-2d061ec694d6?lang=en)). The website's own keyword page, /browse-items/{collection number}?search_api_fulltext={query}, is HTML from an older public module, not a documented interface.
- The ID format is confirmed by OpenAlex, which stores Lehigh records under these IDs, and matches the Islandora OAI module's code. The request address is only the Islandora default.

**Keeping to this university.** The host holds only Lehigh's repository. Accept only preserve.lehigh.edu, and for lookup only IDs that start with oai:preserve.lehigh.edu:node-. The site also holds photographs, archives and collection pages, so to keep to research output accept only records whose page address starts with /lehigh-scholarship/. This means the readable address, as in the known records above, not `/node/{number}`. It cannot be built from the number.

**Other sources.** The project also has a [Finder that reads OpenAlex, an outside index of this repository](../../plugins/r1-repositories/finder-for-lehigh-preserve/README.md). It is not counted as a pass.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- Repository policy: 'Individuals may access publicly available Lehigh Preserve items and metadata free of charge.' Reuse needs a full citation, and 'Any commercial use requires prior written permission'. ([official](https://library.lehigh.edu/about/policies-guidelines/lehigh-preserve-repository-policy))
- Bot checks since October 2024. The library's blog: 'We only challenge a site visitor if their IP is coming from a range that is seeing increased traffic' and 'We never challenge visitors coming from our campus network.' ([official](https://github.com/lehigh-university-libraries/blog/blob/b6069f43776f0fb4a68f34b3fbd6cae27b6ce89d/posts/2024/10/23/turnstile.md))
- The library's developers publish a newer filter, captcha-protect. By default it sends a visitor to a page at /challenge that answers with status 200. Its guide adds: "When `challengeURL` is blank, the default is `429`." So it sends 429 only if a library chose to show the check in place. We have not seen Lehigh's setting. ([official](https://github.com/libops/captcha-protect-docs/blob/6ffe8918aaccd0c4fa6ecf48379b04fb1559c445/configuration.md#L293-L306))
- Use on this site: search summaries of the library's own site repository say that its Traefik settings exempt guest network addresses from captcha-protect, and that requests pass through captcha-protect before they reach Drupal. The files were not opened, so the protected and exempt paths are unknown. ([official](https://github.com/lehigh-university-libraries/isle-preserve))
- We have not read the site's robots.txt. Harvesting terms and a published rate limit were not found. ([where we looked](https://preserve.lehigh.edu/))

## Still open

- What sent the 429: a check for robots or a rate limit?
- Would the library accept a tool that filters listed records, or offer a search address?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
