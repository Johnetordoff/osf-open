"""ClinicalTrials.gov registrations for one lead sponsor.

https://clinicaltrials.gov/data-api/api
The registry pages with tokens, not page numbers. One request for every row up to the wanted
page keeps paging simple and stays under its limit of 1,000 rows.
"""
import re

from finder_core import I, FinderError, clean, form_encode, get, is_safe_integer, num, text_of, trim
from lookup import returned_id

ORIGIN = "https://clinicaltrials.gov"
API = ORIGIN + "/api/v2/studies"
LISTED = ("NCTId", "BriefTitle", "OfficialTitle", "OverallStatus", "StartDate", "StudyFirstPostDate",
          "LastUpdatePostDate", "LeadSponsorName", "HasResults")
DETAIL = LISTED + ("StudyType", "Phase", "Condition", "EnrollmentCount", "BriefSummary")


def normalize(rid):
    found = re.fullmatch(r"(?:https://(?:www\.)?clinicaltrials\.gov/study/)?(NCT[0-9]{8})/?",
                         trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1).upper()


def trials(lead, sponsor, example, **provider):
    """lead is the registry's lead-sponsor search. sponsor is the pattern every record must match."""
    def study(row, detail=False):
        section = get(row, "protocolSection")
        ident, status = get(section, "identificationModule"), get(section, "statusModule")
        name = clean(get(get(get(section, "sponsorCollaboratorsModule"), "leadSponsor"), "name"), 200)
        if not re.match(sponsor, name, I):
            raise FinderError("unavailable")
        rid = returned_id(normalize, get(ident, "nctId"))
        brief, official = clean(get(ident, "briefTitle"), 600), clean(get(ident, "officialTitle"), 600)
        if not (brief or official):
            raise FinderError("schema")

        def date(field):
            return clean(get(get(status, field), "date"), 20) or None
        posted = get(row, "hasResults")
        # The registry heads each study page with its brief title.
        record = {"id": rid, "title": brief or official, "officialTitle": official or None,
                  "url": ORIGIN + "/study/" + rid, "source": "ClinicalTrials.gov registration",
                  "sponsor": name, "status": clean(get(status, "overallStatus"), 60) or None,
                  "started": date("startDateStruct"), "published": date("studyFirstPostDateStruct"),
                  "updated": date("lastUpdatePostDateStruct"),
                  "resultsPosted": posted if isinstance(posted, bool) else None}
        if detail:
            design, conditions = get(section, "designModule"), get(get(section, "conditionsModule"), "conditions")
            phases, count = get(design, "phases"), get(get(design, "enrollmentInfo"), "count")
            record.update(
                studyType=clean(get(design, "studyType"), 60) or None,
                phases=[clean(p, 40) for p in phases[:6]] if isinstance(phases, list) else [],
                conditions=[clean(c, 160) for c in conditions[:20]] if isinstance(conditions, list) else [],
                enrollment=num(count) if is_safe_integer(count) else None,
                summary=clean(get(get(section, "descriptionModule"), "briefSummary"), 1500) or None)
        return record

    async def search(request_json, query, limit, page):
        data = await request_json(API + "?" + form_encode([
            ("query.term", query), ("query.lead", lead), ("pageSize", text_of(limit * page)),
            ("countTotal", "true"), ("fields", ",".join(LISTED))]))
        rows = get(data, "studies")
        if not isinstance(rows, list):
            raise FinderError("schema")
        return {"rows": rows[limit * (page - 1):], "parse": study, "total": get(data, "totalCount")}

    async def record(request_json, rid):
        found = study(await request_json(API + "/" + rid + "?" + form_encode([("fields", ",".join(DETAIL))])), True)
        if found["id"] != rid:
            raise FinderError("schema")
        return found

    return dict(provider, origin=ORIGIN, normalize=normalize, search=search, record=record,
                idHelp="Use an NCT number such as {example} or its ClinicalTrials.gov link.",
                idHelpValues={"example": example})
