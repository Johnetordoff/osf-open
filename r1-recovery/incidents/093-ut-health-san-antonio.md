# 093 · UT Health San Antonio

**Built, not checked live.** The tool for UT Health San Antonio Dataverse, Texas Data Repository is built and passes its offline tests. The live check has not run yet.

## What failed

- **No request to this repository is on record.** On 21 December the tracker listed the university for later, with the condition "resolve known source holds first" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It does not say which hold it means for this university.

## Root cause

The repository was never tried. Earlier work looked in public indexes, which cannot separate this university from the others on the Texas Data Repository ([note](https://github.com/Johnetordoff/osf-open/blob/f3122c6e3b71dece68252b72cc40991964f03925/university/OPENAI-HANDOFF.md#L39)). The project had listed the address of its collection, `uthscsa`, since 21 December, but its Dataverse tool could not limit a search to one collection.

Confidence: medium. To confirm: One live search limited to that collection.

## Correction

The tool searches the UT Health San Antonio collection of the Texas Data Repository directly.

Built: `uthscsa_dataverse_search` and `uthscsa_dataverse_record`. The code is in [`finders.py`](../finders.py) and the settings are in [`campuses.json`](../campuses.json).

**Next step:** Read https://dataverse.tdl.org/robots.txt, then run one live check. If any site of the Texas Digital Library refuses, stop on all of them and write to support@tdl.org.

## Live check

Not run. Nothing was sent to this site yet.

Known public records. The live check looks for the first one. It uses the second search only when the first one finds a single record:

- [Personal Exposure Inventory 1](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi%3A10.18738%2FT8%2FNGVMUS), with the search "personal exposure inventory"
- [Community Firearm Violence and Dental Care Use in Middle Adulthood: Testa et al.](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi%3A10.18738%2FT8%2FTYAUS3), with the search "firearm dental"

## Repository and search

| | |
| --- | --- |
| Official repository | [UT Health San Antonio Dataverse Repository, in the Texas Data Repository](https://dataverse.tdl.org/dataverse/uthscsa) ([official](https://library.uthscsa.edu/data-sharing-preservation/)) |
| Software | Dataverse, run by the Texas Digital Library (TDL). Version 6.10 was planned for April 2026. ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content)) |
| Search | `GET https://dataverse.tdl.org/api/search?q=personal+exposure+inventory&type=dataset&fq=isHarvested%3Afalse&per_page=5&start=0&show_relevance=false&show_facets=false&subtree=uthscsa` ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/4859953153/APIs+-+Introduction+to+Dataverse+APIs)) |
| Exact record | `GET https://dataverse.tdl.org/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18738%2FT8%2FNGVMUS&excludeFiles=true&returnOwners=true` ([official](https://guides.dataverse.org/en/latest/api/native-api.html)) |
| Public page | `https://dataverse.tdl.org/dataset.xhtml?persistentId=doi:{doi}` ([official](https://dataverse.tdl.org/dataset.xhtml?persistentId=doi:10.18738/T8/TYAUS3)) |
| Sign-in | none |

The search and the lookup are the ones the tool sends for the first known record above.

**Keeping to this university.** Many universities share this service. Every search is limited to this university's collection. A lookup succeeds only if that collection holds the dataset. The search can also show datasets that the collection only links to. The lookup decides.

## Limits and permission

Pages outside GitHub were read through search results only, because this environment could not open them when this was written.

- Terms of Use: no 'unreasonable or disproportionately large load', as judged by TDL, and no bypassing of measures TDL uses to restrict access. The page is several years old. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/289079299/Terms+of+Use))
- Community Norms, API section: app makers must have users agree to the API and general terms, show them visibly, and state that they are not affiliated with the repository. ([official](https://texasdigitallibrary.atlassian.net/wiki/spaces/TDRUD/pages/292094101/Community+Norms))
- TDL's script README: 'Following requests to implement manual rate limiting', large batches are slowed down and 'This should not be modified.' The code waits 0.2 seconds after each record and 2 seconds before each round of retries. ([official](https://github.com/TexasDigitalLibrary/tdr-assessment-scripts/blob/0d681c9d4d6a9a8686c742ab4213afb50955fc49/README.md))
- TDL forum, February 2026: staff are working 'to fend off [Texas Data Repository] service disruptions due to heavy traffic', with several projects towards a lasting 'solution for bots'. No method or limit is given. ([official](https://tdl-ir.tdl.org/server/api/core/bitstreams/90e793fe-3b1f-4cbb-b773-870ce18ccfc8/content))
- TDL's notes from a session in June 2026 say that it went from 'whack-a-mole' blocking to scaling, then firewalls, then a browser challenge ('invisible CAPTCHA'). The parts we saw name no sites and no way to be exempted. ([official](https://hosted-files.sched.co/tcdl2026/ed/Battlebots%20for%20Repositories%20BOAF%20Notes%20_%20TCDL%202026.pdf))
- This host's robots.txt was not read. Dataverse's sample file opens dataset pages, closes nearly everything else, including the search and record API, and asks for a 20-second delay. Whether TDL uses it is unknown; its own guide offers the API to users. ([usual for this software, not confirmed here](https://github.com/IQSS/dataverse/blob/897aec68f684852a720cd0fe98ae8c999f3d7cb9/doc/sphinx-guides/source/_static/util/robots.txt))
- Requests for access go to TDL's help desk, support@tdl.org. The office is closed from 23 December 2026 to 1 January 2027, and the help desk is back on 4 January. ([official](https://tdl.org/))

## Still open

- The Texas Digital Library refused our request to Baylor's repository on 20 December (HTTP 403, [run 50592060929](https://github.com/Johnetordoff/osf-open/actions/runs/50592060929)). Does the same filter cover this site?
- The tracker asked to "resolve known source holds first" ([tracker](https://github.com/Johnetordoff/osf-open/issues/104#issuecomment-7897538528)). It names no hold for this university. Which one did it mean?
- The university merged with UT San Antonio on 1 September 2025. Will the collection keep its identifier, `uthscsa`?

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. This university does not sponsor or endorse this work. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)
