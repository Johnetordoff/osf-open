# International university connections — beta, 2026-12-18

Independent research metadata profiles, Python 3.12+ standard library. No
institutional affiliation, partnership, endorsement, API production agreement,
or regulatory certification claimed. No paid services, accounts, login, file
downloads, institutional scraping, automatic retry, persistence, or uploads.
Only a short public search with 1–3 results, or one explicit public record
fetch; no pagination or background enumeration. Provider limits apply. No
private queries, restricted records, credentials, signed links, emails, or
data files are returned. Respect authorization errors, rate limits and
challenge pages; stop rather than retry or circumvent.

## What is connected

| Profile | Read route | Policy review | Remote writes |
|---|---|---|---|
| University of Tokyo | Indirect; OpenAlex repository source S4306402154, exact matching repository location required | [Content](https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/45072846336665-Can-I-freely-use-content-obtained-from-the-UTokyo-Repository), [restrictions](https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/45073071395097-Are-there-any-restrictions-on-the-use-of-items), [links](https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/53179974376985-Can-I-link-to-the-UTokyo-Repository). No direct reads from university servers; no bulk automated searches or downloads. | Disabled. [Eligibility](https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/45073398918297-Who-is-eligible-to-deposit-research-outputs): currently affiliated faculty/staff/graduate students or eligible earlier work; [Self Archive](https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/56721936186265-Deposit-Research-Data-via-UTokyo-Repository-Self-Archive) needs account/registration, rights and public-release review. |
| Kyoto University | Indirect; OpenAlex repository source S4306401454, exact matching repository location required | [Operational Guidelines](https://www.kulib.kyoto-u.ac.jp/uploads/oa_KURENAI-policy_en.pdf), Arts. 8, 10; no overload, external duplicated data/metadata acquisition under Art. 5(4) requires application. [Content terms](https://www.kulib.kyoto-u.ac.jp/openaccess/1404120) govern rights per record; unknown license does not authorize reuse of content. No direct repository harvest. | Disabled. Arts. 2–6 require eligible affiliates/groups or approved authors, registration procedure and clearance of third-party rights. [Official deposit instructions](https://www.kulib.kyoto-u.ac.jp/openaccess/1404333?lang=en). |
| Peking University | Direct; institutional Dataverse public published dataset search and DOI fetch | [PKU handbook](https://opendata.pku.edu.cn/handbook.xhtml) identifies a Dataverse derivative, public anonymous access to some data, controlled access and identity review for restricted data. Official [library research data services](https://www.lib.pku.edu.cn/portal/en/node/3388). Standard [Dataverse Native API](https://guides.dataverse.org/en/4.6/api/native-api.html) and public search routes. Provider-specific API conditions/permission for broad app distribution still need confirmation (handbook web challenge observed; no bypass). No restricted content or file calls; return citation metadata only; original item license/terms prevail. | Disabled. Handbook indexed excerpt describes beta creation/publishing as restricted to university-authenticated users. Do not infer publishing rights from a normal or anonymous account; verify current rules, collection role and approved API, sandbox and authorization. |

OpenAlex metadata licensing: [free CC0 data and free budget](https://help.openalex.org/access/pricing/).
[Repository filters](https://help.openalex.org/data/sources/repositories/) verify
the institutional source location, not mere author affiliation; source content
terms continue to apply. The Tokyo and Kyoto source identities were each
confirmed against the live OpenAlex sources API (source IDs above and actual
host institution). [NII announces its IRDB/OpenAlex metadata
collaboration](https://www.nii.ac.jp/en/news/release/2026/0818.html); do not
assume every indexed record originated from IRDB, or NII has partnered with
OSF Open. The app uses the anonymous free allowance; no payment account or API
key supplied. Stop at provider free limits; never add paid credentials or
automatic retries. No NII-specific direct API access yet.

Tsinghua [OpenSign](https://lib.tsinghua.edu.cn/info/1073/7244.htm) is referral
only: public service exists, but no documented authorized API confirmed.
PKU's separate institutional publications repository is likewise not the data
catalog profile. CiNii requires [API registration](https://support.nii.ac.jp/en/cinii/api/developer);
no app ID requested or terms accepted on behalf of the owner.

## Reproduce live workflows

From this directory:

    python -B institutions.py utokyo search science
    python -B institutions.py utokyo fetch W7166127860
    python -B institutions.py kyoto search 科学
    python -B institutions.py kyoto fetch W642510776
    python -B institutions.py pku search 气候
    python -B institutions.py pku fetch doi:10.18170/DVN/SXBFQM

Acceptance on Python 3.12.16 on 2026-12-18: all three public searches and
exact fetches succeeded, matching IDs and titles (six successful adapter API
calls; source identity discovery separately confirmed).

* Tokyo: W7166127860, Role-based Research Knowledge Graph of Japanese Research
  Projects Active in FY2020–FY2025, matching repository location (S4306402154):
  https://doi.org/10.82337/1000015. Metadata indicates CC BY source content.
* Kyoto: W642510776, 人の科学・人間科学・社会科学, S4306401454:
  https://hdl.handle.net/2433/282298. Source content license unknown—do not
  assume redistribution allowed.
* PKU: doi:10.18170/DVN/SXBFQM, Historical Monitoring Data Set of Air Pollution
  in Beijing, https://doi.org/10.18170/DVN/SXBFQM. Exact DOI components and
  latestVersion RELEASED verified, version 1.0, CC0, terms present. Query
  气候 matched the English title. Initial version-only response lacked DOI
  components, so fetch now uses the documented public dataset endpoint and
  verifies top-level DOI and published state.

10 deterministic policy/normalization tests also passed; these are not a
substitute for live checks. The three beta prototypes have not been
packaged/deployed in an actual Open Scholarship Framework app yet. Complete
app/native-client workflow, provider usage-policy review, and per-integration
privacy-preserving analytics release gate before public website advertising.
No actual university repository writes or privileged access performed.

## Write qualification

    python -B institutions.py utokyo write-status
    python -B institutions.py kyoto write-status
    python -B institutions.py pku write-status

Commands are local policy/official workflow guides, not remote submissions.
The public connector contains **no HTTP POST, PUT, PATCH, DELETE, or upload
operation**. Do not put credentials into this repository or pretend the
official portal is a supported write API. To add a qualified write adapter,
require documented and institution-approved write API/role, provider-specific
terms and privacy review, verified institutional eligibility, rights and
consents, explicitly approved disposable sandbox and test action, secure
credentials, a preview and confirmation, exclusive idempotency receipt,
and third-party verification. Never upload a synthetic QA record to a live
academic collection. If a documented permitted API does not exist, refer
eligible users to the official deposit process rather than automate it.


Packaged beta workflow regression (2026-12-18): a clean extracted local CLI
rejected Kyoto's indexed legacy HTTP Handle landing link. OpenAlex's exact
source location W642510776 confirmed http://hdl.handle.net/2433/282298.
Normalize only a plain, exact hdl.handle.net identifier to its HTTPS resolver,
with no query, fragment, arbitrary host, or subsequent request to the university.
This keeps source provenance while allowing the legitimate canonical link.
