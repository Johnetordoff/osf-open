# R1 University Publishers (187 products)

One private-beta Publisher per R1 university, built from a survey of how each campus takes deposits. See the [full table](SURVEY.md).

| Class | Meaning | Destinations |
| --- | --- | ---: |
| Authenticated API | A page we read shows that affiliates can deposit, and the platform documents deposit with a token | 63 |
| Institutional or mediated | Staff, a library or a thesis office receives, reviews or uploads the work | 172 |
| Manual submission | Authors use the repository's website, and the pages we read show no review or token route | 96 |
| Unverified | No deposit route confirmed on a page we read | 18 |

Of the 187 universities, 62 have at least one destination in the first class. For 35 of them it is a repository of their own or a campus collection on a shared Dataverse. For the other 27 it is Dryad.

## Limits of the survey

- **No repository was tested.** No account, token, draft or deposit was used. The first class describes documents, not a successful call.
- **Nine of the 63** have a campus page that itself mentions the API. Eight more are in the Texas Data Repository, whose operator documents token uploads for its depositors, though only into a dataset that already exists. The other 46 rest on the platform's own documentation. A campus may have switched tokens off for depositors. `basis` in the evidence file says which is which.
- **Pages were read from a cache in some cases.** Each finding has the date of the copy.
- **Dryad** charges a publishing fee unless the membership covers it. Check before every deposit.
- **Illinois Data Bank** documents a token route that adds files to a draft made on its website. It has no adapter here.
- **NYU UltraViolet** runs InvenioRDM, but NYU rules out API uploads by depositors, so it is mediated.
- **UD Dataverse** at Delaware is mediated too. Staff grant upload permission first, and the use policy bars automated use. The policy doesn't name the API, so ask the library before any token deposit.
- **Every university now has a confirmed route**, though some cover theses only. The 18 unverified entries are extra collections, retired sites or pages that could not be read.
- **Provider holds** stay in force. Boston College Dataverse and the UC Berkeley Library Dataverse are unverified.
- **Not a promise.** A route is not permission, a price, a partnership or acceptance.

## Build

From the repository root, with Python 3.12 or later, choose a new output folder:

```sh
python3 -B publishers/r1/build.py --output dist/r1-publishers
python3 -B publishers/r1/build.py --output dist/one --campus publisher-for-yale-university
(cd publishers/r1 && python3 -B -m unittest test_build)
```

Each package is `publisher-for-<campus>`, with the same campus name as its Finder. It holds a skill, the deposit tool, only its own campus's routes, and no MCP server. Live drafts are off. The five existing Publisher betas keep their names. Packages use the shared draft artwork, are not in any marketplace and have not passed the [release gate](../../docs/finders/RELEASE-GATE.md) or the [analytics gate](../../analytics/RELEASE_GATE.md). Combined Finder and Publisher editions wait until both parts qualify.

## Update a route

Change the destination in both `../deposit/routes.json` and `evidence.json`, with the page you read, its date and a short finding in your own words. Update `SURVEY.md` and the counts here. A search result alone never confirms a route. The tests check that the two files agree, that every class has a page behind it and that the IDs match the [shared Study Ledger directory](../../study-ledger/review/INSTITUTIONS.md).
