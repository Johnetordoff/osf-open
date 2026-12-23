# 067 · Princeton University

**Built, not checked live.** The tool for Princeton Data Commons is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)).

## Root cause

Princeton's own site was never tried. The project used DataCite instead, because the site's JSON addresses are not documented and appear only in its public source code. The tracker's hold gives no reason. It probably reflects the human check in front of the HTML pages.

Confidence: medium. To confirm: One search answered with JSON, while the record page shows the human check.

## Correction

The tool reads the catalogue's own JSON pages, which its robots.txt leaves open. It never opens the HTML pages, which are behind a human check.

Built: `princeton_data_commons_direct_search` and `princeton_data_commons_direct_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

## Live check

Not run. This environment's network does not reach the site, so nothing was sent.

Known public records for the check:

- [Drag reduction measurements in an azimuthally oscillating turbulent pipe flow](https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-3qmb-ne46), with the search "turbulent pipe flow"
- [Laboratory study of the failed torus mechanism in arched, line-tied, magnetic flux ropes](https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-k547-cq20), with the search "magnetic flux ropes torus"

## Repository and search

| | |
| --- | --- |
| Official repository | [Princeton Data Commons (PDC Discovery)](https://datacommons.princeton.edu/discovery/) ([official](https://datacommons.princeton.edu/discovery/about)) |
| Software | Blacklight, in the library's own application, `pdc_discovery` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/Gemfile.lock)) |
| Search | `GET https://datacommons.princeton.edu/discovery/catalog.json?q=turbulent+pipe+flow&search_field=all_fields&page=1&per_page=5` ([its public source code](https://github.com/projectblacklight/blacklight/blob/v8.13.0/app/views/catalog/index.json.jbuilder)) |
| Exact record | `GET https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-3qmb-ne46/raw.json` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/app/models/document_export.rb)) |
| Public page | `https://datacommons.princeton.edu/discovery/catalog/{id}` ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/app/views/catalog/show.html.erb)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** This site holds only Princeton's data. A lookup succeeds only if the work is approved and not withdrawn.

**Other sources.** Princeton's faculty articles are in a separate Open Access Repository, which is moving to new software.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment cannot open them.

- Bot wall: HTML pages under /discovery/catalog go to a Cloudflare Turnstile page at /challenge. The production file says 'Challenge after only 1 request' and 'everyone's getting challenged'. ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/deploy/production.hcl))
- The wall's protected routes include /discovery/catalog, with no file extensions listed. The plugin's README says protected routes 'only protect html files' by default, so addresses ending in .json fall outside it. This is a default, not a stated permission. ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/deploy/bot-plugin-production.tpl.yml))
- The library has a process for outside programs: 'How to allow a partner through the bot wall' (add their fixed IP range, or a domain). ([its public source code](https://github.com/pulibrary/princeton_ansible/blob/e3058dd974f435aa759d651ddb3012d52540c8ad/nomad/traefik-wall/README.md))
- The app's robots.txt has no Disallow line, only a sitemap address. It may not be served at the host root, because nginx redirects every root path to /discovery/. ([its public source code](https://github.com/pulibrary/pdc_discovery/blob/4de8f3babd2e2b2615ac221a0a9dfec1dc779c7f/public/robots.txt))
- About page: 'Anyone can browse, download, and investigate the items, free of charge.' No API terms or rate limit were found. ([official](https://datacommons.princeton.edu/discovery/about))

## Still open

- Does the library welcome programs on its JSON addresses, given that it checks every visitor on the HTML pages?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
