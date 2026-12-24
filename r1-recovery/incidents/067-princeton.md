# 067 · Princeton University

**On hold: needs permission.** The tool for Princeton Data Commons is built and passes its offline tests. It is switched off until the library agrees, because its human check is meant to cover the addresses that the tool uses.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later, in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say whether that means this university, or which hold.
- **20 December: approved, not built.** The project's [product queue](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/institutional-finders/QUEUE.md#L17) lists this repository with the note "Confirm current PDC endpoint; not legacy DataSpace".

## Root cause

Not established. Princeton's own site was never tried. The project's existing Finder reads DataCite, a register of DOIs, and not Princeton's site ([#127](https://github.com/Johnetordoff/osf-open/pull/127)). The reason is not on record. The tracker may mean a hold here, but does not say so. It may reflect the human check in front of Princeton's catalog.

Confidence: low. To confirm: The project owner says what the hold was, or Princeton's research data team says whether programs may use its JSON addresses.

## Correction

The tool reads the catalog's JSON pages. The library's notes say that its human check is meant for everything under `/catalog`. The JSON pages are missed only because the filter looks at HTML pages by default. That is not permission, so we send nothing until the library agrees.

Built: `princeton_data_commons_direct_search` and `princeton_data_commons_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask Princeton Research Data Service, prds@princeton.edu, whether light use of the JSON pages is welcome, and how a small read-only tool could be let through. When they agree and the project owner lifts the hold, read the site's robots.txt, then run one live check. It can show everything except the title on the public page, because the human check stands in front of the record pages. A person opens the page once and compares the title. The project owner decides whether that completes the check.

## Live check

Not run. We ask the library first, so no request was sent.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Drag reduction measurements in an azimuthally oscillating turbulent pipe flow](https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-3qmb-ne46), with the search "turbulent pipe flow"
- [Laboratory study of the failed torus mechanism in arched, line-tied, magnetic flux ropes](https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-k547-cq20), with the search "magnetic flux ropes torus"

## Repository and search

| | |
| --- | --- |
| Official repository | [Princeton Data Commons (PDC Discovery)](https://datacommons.princeton.edu/discovery/) ([official](https://datacommons.princeton.edu/discovery/about)) |
| Software | Blacklight, in the library's own application, `pdc_discovery` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/Gemfile.lock)) |
| Search | `GET https://datacommons.princeton.edu/discovery/catalog.json?q=turbulent+pipe+flow&search_field=all_fields&page=1&per_page=5` ([its public source code](https://github.com/projectblacklight/blacklight/blob/v8.13.0/app/views/catalog/index.json.jbuilder)) |
| Exact record | `GET https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-3qmb-ne46/raw.json` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/app/controllers/catalog_controller.rb#L47)) |
| Public page | `https://datacommons.princeton.edu/discovery/catalog/{id}` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/app/views/catalog/show.html.erb)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only Princeton's data. A lookup succeeds only if the work is approved and not withdrawn. The search can still list withdrawn works, and the tool says so with every search.

**Other sources.** Princeton's faculty articles are in a separate Open Access Repository, which is moving to new software.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check", here nothing, and the public interfaces of DataCite and OpenAlex.

- Bot wall: HTML pages under /discovery/catalog go to a Cloudflare Turnstile page at /challenge. The production file says 'Challenge after only 1 request' and 'everyone's getting challenged'. ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/deploy/production.hcl))
- The library's notes say that its check "protects anything that hits the `/catalog` route or a child thereof". Addresses that end in .json are missed only because the filter looks at HTML pages by default ([its README](https://github.com/libops/captcha-protect/blob/d4d736eee614a3430afae93d6fbb2282912de14a/README.md#L167)). No page or commit says that they were left open on purpose, so this is not permission. ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/README.md#L88))
- The library lets approved programs through: "Sometimes we have vendors that programmatically access our resources and we want to let them through." Its notes describe adding a partner's fixed address range or domain to a list, so the way in is to ask. ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/README.md))
- The app's robots.txt has no Disallow line, only a sitemap address. It may not be served at the host root, because nginx redirects every root path to /discovery/. ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/public/robots.txt))
- About page: 'Anyone can browse, download, and investigate the items, free of charge.' No API terms or rate limit were found. ([official](https://datacommons.princeton.edu/discovery/about))

## Still open

- Is light use of the catalog's JSON addresses welcome?
- How would the library let a small read-only tool through its human check?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
