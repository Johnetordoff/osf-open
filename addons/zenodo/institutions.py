"""Institution-specific public metadata adapters; no institutional writes."""
import argparse,json,xml.etree.ElementTree as ET
import re
from urllib.parse import unquote, urlencode
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from zenodo import NoRedirect, AdapterError, MAX_BYTES

UVA="https://dataverse.lib.virginia.edu/api/search"
UVA_PUBLISHED = "https://dataverse.lib.virginia.edu/api/datasets/:persistentId/versions/:latest-published"
UVA_DOI = re.compile(r"(?:doi:\s*|https://doi\.org/)?(10\.18130/(?:[a-z0-9][a-z0-9._-]*/)*[a-z0-9][a-z0-9._-]*)",
                     re.ASCII | re.I)
VCU="https://scholarscompass.vcu.edu/do/oai/"
NS={"o":"http://www.openarchives.org/OAI/2.0/","dc":"http://purl.org/dc/elements/1.1/"}

def get(url):
    try:
        with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"OSF-Open-Institutional/0.1"}),timeout=15) as r: data=r.read(MAX_BYTES+1)
    except (HTTPError,URLError,OSError,TimeoutError): raise AdapterError("Institution repository unavailable; no retry") from None
    if len(data)>MAX_BYTES: raise AdapterError("Response too large")
    return data

def _published_citation(doi, transport):
    """Look up one released version by persistent ID. Never fall back to ranking."""
    url = UVA_PUBLISHED + "?" + urlencode({"persistentId": "doi:" + doi, "excludeFiles": "true"})
    raw = transport(url)
    try:
        response = json.loads(raw)
        data = response["data"]
        pid = data["datasetPersistentId"]
        major, minor = data["versionNumber"], data["versionMinorNumber"]
        fields = data["metadataBlocks"]["citation"]["fields"]
        title, = [f["value"] for f in fields if f["typeName"] == "title"]
        if (response["status"] != "OK" or data["versionState"] != "RELEASED"
                or not isinstance(pid, str) or pid.lower() != "doi:" + doi.lower()
                or type(major) is not int or major < 1 or type(minor) is not int or minor < 0
                or not isinstance(title, str) or not title.strip()):
            raise ValueError
        authors = [author["authorName"]["value"] for f in fields if f["typeName"] == "author"
                   for author in f["value"] if "authorName" in author]
        if any(not isinstance(name, str) for name in authors):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise AdapterError("Could not verify the requested published UVA dataset.") from None
    return {"provider": "uva-libradata", "id": "doi:" + pid[4:], "source": "https://doi.org/" + pid[4:],
            "title": title.strip(), "version": f"{major}.{minor}", "creators": authors,
            "publication_date": data.get("releaseTime")}


def uva_search(query,size=5,transport=get):
    if not isinstance(query,str) or not query.strip() or len(query)>300 or type(size) is not int or not 1<=size<=25:
        raise ValueError("Invalid query or result limit")
    text = query.strip()
    match = UVA_DOI.fullmatch(text)
    if match:
        return [_published_citation(match.group(1), transport)]
    if re.match(r"^(?:doi:|https?://|10\.\d{4,})", text, re.I):
        raise ValueError("Use a clean UVA DOI, its https://doi.org/ link, or public keywords.")
    raw = transport(UVA + "?" + urlencode({"q": query, "type": "dataset", "per_page": size}))
    try:
        data = json.loads(raw)
        items = data["data"]["items"]
        if data["status"] != "OK" or not isinstance(items, list) or len(items) > size:
            raise ValueError
        results = []
        for item in items:
            pid, title = item["global_id"], item["name"]
            if (not isinstance(pid, str) or not pid.lower().startswith("doi:")
                    or not UVA_DOI.fullmatch(pid[4:]) or UVA_DOI.fullmatch(pid[4:]).group(1) != pid[4:]
                    or not isinstance(title, str) or not title.strip()):
                raise ValueError
            resolver = "https://doi.org/" + pid[4:]
            source = item.get("url", resolver)
            native = "https://dataverse.lib.virginia.edu/dataset.xhtml?persistentId=" + pid
            if not isinstance(source, str) or unquote(source).lower() not in (resolver.lower(), native.lower()):
                raise ValueError
            results.append({"provider": "uva-libradata", "id": pid, "title": title,
                            "source": resolver, "creators": item.get("authors", []),
                            "publication_date": item.get("published_at")})
        return results
    except (ValueError, TypeError, KeyError):
        raise AdapterError("Invalid Dataverse search response.") from None


def vcu_identify(transport=get):
    try:
        root = ET.fromstring(transport(VCU + "?verb=Identify"))
    except ET.ParseError:
        raise AdapterError("Invalid repository identification response.") from None
    if root.tag!="{http://www.openarchives.org/OAI/2.0/}OAI-PMH": raise AdapterError("Not OAI-PMH")
    identities = root.findall("o:Identify", NS)
    if root.findall("o:error", NS) or len(identities) != 1:
        raise AdapterError("Missing or ambiguous repository identification")
    names = identities[0].findall("o:repositoryName", NS)
    name = names[0].text if len(names) == 1 else None
    if not name or not re.search(r"\b(?:VCU|Virginia Commonwealth University)\b", name, re.I):
        raise AdapterError("Repository identity missing or mismatched")
    return {"provider":"vcu-scholars-compass","name":name,"base_url":VCU,"mode":"public metadata harvesting"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider",choices=["uva","vcu"])
    parser.add_argument("query",nargs="?",default="*")
    a=parser.parse_args()
    print(json.dumps(uva_search(a.query,1) if a.provider=="uva" else vcu_identify(),indent=2))
if __name__=="__main__": main()
