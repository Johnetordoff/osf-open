# 093 · UT Health San Antonio

**On hold: refused.** The tool for the UT Health San Antonio collection of the Texas Data Repository is built and passes its offline tests. On 23 December 2026 the site answered our first request, for its robots.txt, with HTTP 403. We sent nothing more, and the tool is switched off until the Texas Digital Library agrees.

## What failed

- **No request to this repository was on record before 23 December 2026.** On 21 December the tracker listed the university for later, in a group that ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say whether that means this university, or which hold.
- **23 December, 22:01:22 UTC: refused.** Our first request, for `https://dataverse.tdl.org/robots.txt`, was answered with HTTP 403 and the page "Request blocked" by CloudFront, a service in front of the site ([receipt](../receipts/093.json)).

## Root cause

As far as the records show, this repository was never tried before 23 December 2026. Earlier work looked in public indexes, which cannot separate this university from the others on the Texas Data Repository ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/OPENAI-HANDOFF.md#L39)). Since 21 December the project's directory has listed the address of its collection, `uthscsa`, and that name is all that a limited search needs. Why the university waited is not on record. On 23 December the site refused our first request, for its robots.txt. The answer came from CloudFront, a service in front of the site, so a filter refused us there. We do not know which rule it was.

Confidence: medium. To confirm: The Texas Digital Library says which rule refused us.

## Correction

The tool searches the UT Health San Antonio collection of the Texas Data Repository directly.

Built: `uthscsa_dataverse_search` and `uthscsa_dataverse_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Ask the Texas Digital Library, support@tdl.org, for permission. Its help desk is back on 4 January 2027. When it agrees and the owner lifts the hold, read https://dataverse.tdl.org/robots.txt, then run one live check with the pause that it asks for.

## Live check

- **23 December 2026, 22:01:22 UTC, one request.** We asked the site for its robots.txt. It refused: "Request blocked". HTTP 403.

Every request, with its time, address and HTTP status: [receipts/093.json](../receipts/093.json). The text of the answers is not kept there. The check of the tool has not run.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds too few records for a second page:

- [Personal Exposure Inventory 1](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi%3A10.18738%2FT8%2FNGVMUS), with the search "personal exposure inventory"
- [Community Firearm Violence and Dental Care Use in Middle Adulthood: Testa et al.](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi%3A10.18738%2FT8%2FTYAUS3), with the search "firearm dental"

## Repository and search

| | |
| --- | --- |
| Official repository | [UT Health San Antonio Dataverse Repository, in the Texas Data Repository](https://dataverse.tdl.org/dataverse/uthscsa) ([official](https://library.uthscsa.edu/data-sharing-preservation/)) |
| Software | Dataverse, run by the Texas Digital Library (TDL). Version 6.10 was planned for April 2026 ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content)), but we have not confirmed it. Our lookup needs 6.2 or later. |
| Search | `GET https://dataverse.tdl.org/api/search?q=personal+exposure+inventory&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0&subtree=uthscsa` ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/4859953153/APIs+-+Introduction+to+Dataverse+APIs)) |
| Exact record | `GET https://dataverse.tdl.org/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18738%2FT8%2FNGVMUS&excludeFiles=true&returnOwners=true` ([official](https://guides.dataverse.org/en/latest/api/native-api.html)) |
| Public page | `https://dataverse.tdl.org/dataset.xhtml?persistentId=doi:{doi}` ([official](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi:10.18738/T8/TYAUS3)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Many universities share this service. Every search is limited to this university's collection. A lookup succeeds only if that collection holds the dataset. The search can also show datasets that the collection only links to. The lookup decides.

## Limits and permission

Most pages outside GitHub were read through search results only, because our test environment could not open them at the time. We read directly only what is listed under "Live check" and the public interfaces of DataCite and OpenAlex.

- Terms of Use: no 'unreasonable or disproportionately large load', as judged by TDL, and no bypassing of measures TDL uses to restrict access. The page is several years old. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/289079299/Terms+of+Use))
- Community Norms, API section: app makers must have users agree to the API and general terms, show them visibly, and state that they are not affiliated with the repository. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/292094101/Community+Norms))
- TDL's script README: 'Following requests to implement manual rate limiting', large batches are slowed down and 'This should not be modified.' The [code](https://github.com/TexasDigitalLibrary/tdr-assessment-scripts/blob/0d681c9d4d6a9a8686c742ab4213afb50955fc49/dataverse-file-assessment.ipynb) waits 0.2 seconds after each record and 2 seconds before each round of retries. ([official](https://github.com/TexasDigitalLibrary/tdr-assessment-scripts/blob/0d681c9d4d6a9a8686c742ab4213afb50955fc49/README.md))
- TDL forum, February 2026: staff are working 'to fend off [Texas Data Repository] service disruptions due to heavy traffic', with several projects towards a lasting 'solution for bots'. No method or limit is given. ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content))
- TDL's notes from a session in June 2026 say that it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts we saw name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- This host refused our request for its robots.txt on 23 December 2026 (HTTP 403), so we have not read it. Dataverse's sample file opens dataset pages, closes nearly everything else, including the search and record API, and asks for a 20-second delay. Whether TDL uses it is unknown; its own guide offers the API to users. ([usual for this software, not confirmed here](https://github.com/IQSS/dataverse/blob/897aec68f684852a720cd0fe98ae8c999f3d7cb9/doc/sphinx-guides/source/_static/util/robots.txt))
- Requests for access go to TDL's help desk, support@tdl.org. The office is closed from 23 December 2026 to 1 January 2027, and the help desk is back on 4 January. ([official](https://tdl.org/))

## Still open

- Baylor's repository, on the same service, refused our search on 20 December (HTTP 403, [run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). Did the same filter refuse us here on 23 December?
- The tracker's list ends with "(resolve known source holds first)" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). Does that mean this university, and which hold?
- The university merged with UT San Antonio on 1 September 2025. Will the collection keep its identifier, `uthscsa`?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
