# What the court directory covers

The directory was compiled from public documentation on December 20, 2026. The federal courts were checked again on December 26, 2026 against the judiciary's [list of court websites](https://www.uscourts.gov/about-federal-courts/court-role-and-structure/court-website-links) and GovInfo's [list of courts](https://www.govinfo.gov/app/collection/uscourts). Each entry has a fixed ID, a jurisdiction, an official source link, the page that documents it and a note on access.

| Group | Entries | What an entry means |
| --- | ---: | --- |
| Federal | 202 | The Supreme Court, 13 appeals courts, 94 district courts and 94 GovInfo codes for bankruptcy courts |
| State and local territory | 56 | The 50 states, D.C., Puerto Rico, Guam, the Northern Mariana Islands, the U.S. Virgin Islands and American Samoa |
| Specialized | 19 | National specialized courts and panels, military courts, immigration appeals, tribal and bankruptcy appeal leads |

This plugin includes the 56 state and local territory entries.

Entries are not a count of courts. State trial divisions, tribal courts and immigration courts are not listed one by one. Federal courts in the territories are separate from local territorial courts.

## Access notes

- `documentation_only` means the source is documented, but nobody has tested automated access.
- `access_review` means the link is a lead. Confirm that it is the official site and what it allows.
- `rss_index_listed: listed` means that GovInfo lists the court and `source_url` opens its opinions by year. `not_matched` means that GovInfo did not list it, as with the Southern District of New York. `source_url` is then the court's own site. It does not mean that the court publishes nothing.
- `court_url` is the court's own website.
- `live_qa: not_run` means no live lookup has been made through this directory.

## Where official sources publish

| Source | What to know |
| --- | --- |
| [Supreme Court opinions](https://www.supremecourt.gov/opinions/slipopinion) | A slip opinion can be corrected before the bound U.S. Reports. |
| [GovInfo court opinions](https://www.govinfo.gov/app/collection/uscourts) | Opinions of 168 federal courts, by court and year. One case can hold several opinions. [About the collection](https://www.govinfo.gov/help/uscourts). |
| [Federal Circuit opinions](https://www.cafc.uscourts.gov/home/case-information/opinions-orders/) | Opinions and orders for one appeals court. |
| [PACER](https://www.pacer.uscourts.gov/pacer-pricing-how-fees-work) | Needs an account and charges fees. This plugin never uses it. |
| [Tax Court opinions](https://www.ustaxcourt.gov/find-an-opinion/) | Search by keyword, docket, judge or date on the court's site. |
| [Veterans Claims opinions](https://uscourts.cavc.gov/opinions.php) | Precedential, panel and single-judge decisions differ in weight. |
| [Immigration precedent decisions](https://www.justice.gov/eoir/foia-opinions-and-orders) | Published volumes only, never individual case status. |
| State courts | Rules and sites differ. [New York](https://www.nycourts.gov/Reporter/decisions.htm), [California](https://courts.ca.gov/opinions), [Pennsylvania](https://www.pacourts.us/courts/supreme-court/court-opinions), [Florida](https://supremecourt.flcourts.gov/Opinions/Opinion-Search-For-All-Appellate-Courts) and [Delaware](https://courts.delaware.gov/Opinions/) publish opinions online. |

## Limits

A directory entry is not legal authority. Check the opinion, its date, corrections and later history at the official source. This plugin gives no legal advice, files nothing and never looks up private individuals.
