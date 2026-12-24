"""Museum and herbarium specimens: four collections that publish their records in GBIF.

https://techdocs.gbif.org/en/openapi/v1/occurrence
"""
import re

from finder_core import FinderError, I, clean, form_encode, get, is_safe_integer, num, text_of, trim
from lookup import returned_id

ORIGIN = "https://api.gbif.org"
# The columns of a record that a search result shows, and those that only the full record adds.
SHOWN = {"scientificName": 200, "family": 80, "catalogNumber": 80, "basisOfRecord": 40, "country": 80, "eventDate": 40}
ADDED = {"acceptedScientificName": 200, "typeStatus": 80, "institutionCode": 80, "collectionCode": 80, "stateProvince": 120,
         "locality": 400, "recordedBy": 300, "identifiedBy": 200, "datasetName": 200, "rightsHolder": 200, "license": 200}


def normalize(rid):
    found = re.fullmatch(r"(?:https://www\.gbif\.org/occurrence/)?([1-9][0-9]{0,14})/?", trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    return found.group(1)


def collection(key, name, dataset, example):
    def specimen(row, detail=False):
        if get(row, "datasetKey") != dataset:
            raise FinderError("unavailable")
        number = get(row, "key")
        rid = returned_id(normalize, text_of(num(number)) if is_safe_integer(number) else None)
        fields = {k: clean(get(row, k), size) or None for k, size in (SHOWN | ADDED if detail else SHOWN).items()}
        title = fields["scientificName"] or "Specimen without a published name"
        return {"id": rid, "title": title + (", " + fields["catalogNumber"] if fields["catalogNumber"] else ""),
                "url": "https://www.gbif.org/occurrence/" + rid, "source": name + ", in GBIF", **fields}

    async def search(request_json, query, limit, page):
        data = await request_json(ORIGIN + "/v1/occurrence/search?" + form_encode([
            ("datasetKey", dataset), ("q", query), ("limit", text_of(limit)), ("offset", text_of(limit * (page - 1)))]))
        return {"rows": get(data, "results"), "parse": specimen, "total": get(data, "count")}

    async def record(request_json, rid):
        found = specimen(await request_json(ORIGIN + "/v1/occurrence/" + rid), True)
        if found["id"] != rid:
            raise FinderError("schema")
        return found
    return {"key": key.replace("-", "_"), "name": name, "origin": ORIGIN,
            "searchBy": "by scientific name, place, collector or catalog number",
            "idHelp": "Use a GBIF occurrence number such as {example}, or its link on gbif.org.", "idHelpValues": {"example": example},
            "normalize": normalize, "search": search, "record": record}


PROVIDERS = {key: collection(key, *about) for key, about in {
    "ans-malacology": ("Academy of Natural Sciences Malacology", "86b50d88-f762-11e1-a439-00145eb45e9a", "865016301"),
    "harvard-herbaria": ("Harvard University Herbaria", "861e6afe-f762-11e1-a439-00145eb45e9a", "1998488766"),
    "harvard-mcz": ("Harvard Museum of Comparative Zoology", "4bfac3ea-8763-4f4b-a71a-76a6f5f243d3", "476568070"),
    "nybg-herbarium": ("New York Botanical Garden Herbarium", "d415c253-4d61-4459-9d25-4015b9084fb0", "1928911081"),
}.items()}
