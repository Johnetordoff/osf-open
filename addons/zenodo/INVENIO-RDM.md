# Direct API connection: Zenodo Sandbox and NYU UltraViolet

18 Dec 2026, isolated Linux, Python standard library, no browser and no credentials used. Both provider-specific public record lookups via the actual adapter succeeded. Six offline tests passed. The independent raw API checks returned HTTP 200 on both origins.

| Provider | Public test fixture ID | DOI | Result |
| --- | --- | --- | --- |
| Zenodo Sandbox | 664615 | 10.5072/zenodo.664615 | normalized title, date, author, source URL |
| NYU UltraViolet | 8kwtw-sfc84 | 10.58153/8kwtw-sfc84 | normalized title, date, author, source URL |

Run `python3 -m unittest -v test_invenio_read`; public commands `python3 invenio_read.py zenodo-sandbox fetch 664615`, `python3 invenio_read.py ultraviolet fetch 8kwtw-sfc84`. These are existing external records, not our deposit. Search fixture-tested; live search not claimed. Both provider origins fixed, no automatic redirect, bounded requests; no write methods.

NYU docs: https://ultraviolet.library.nyu.edu/documentation-api. Zenodo docs: https://developers.zenodo.org/. Institutional restricted read and deposit need authorized separate credentials; no UltraViolet production write or institutional outreach. Sandbox publisher remains gated on Zenodo sandbox token; OAuth requires registered client and consent. No tokens configured here. No additional spending.
