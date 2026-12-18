"""Institution-specific public metadata adapters; no institutional writes."""
import argparse,json,xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from zenodo import NoRedirect, AdapterError, MAX_BYTES

UVA="https://dataverse.lib.virginia.edu/api/search"
VCU="https://scholarscompass.vcu.edu/do/oai/"
NS={"o":"http://www.openarchives.org/OAI/2.0/","dc":"http://purl.org/dc/elements/1.1/"}

def get(url):
    try:
        with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"OSF-Open-Institutional/0.1"}),timeout=15) as r: data=r.read(MAX_BYTES+1)
    except (HTTPError,URLError,OSError,TimeoutError): raise AdapterError("Institution repository unavailable; no retry") from None
    if len(data)>MAX_BYTES: raise AdapterError("Response too large")
    return data

def uva_search(query,size=5,transport=get):
    if not isinstance(query,str) or not query.strip() or len(query)>300 or type(size) is not int or not 1<=size<=25:
        raise ValueError("Invalid query or result limit")
    data=json.loads(transport(UVA+"?"+urlencode({"q":query,"type":"dataset","per_page":size})))
    if data.get("status")!="OK": raise AdapterError("Dataverse query failed")
    return [{"provider":"uva-libradata","id":v.get("global_id"),"title":v.get("name"),"source":v.get("url"),
             "creators":v.get("authors",[]),"publication_date":v.get("published_at")} for v in data["data"]["items"]]

def vcu_identify(transport=get):
    root=ET.fromstring(transport(VCU+"?verb=Identify"))
    if root.tag!="{http://www.openarchives.org/OAI/2.0/}OAI-PMH": raise AdapterError("Not OAI-PMH")
    name=root.findtext("o:Identify/o:repositoryName",namespaces=NS)
    if not name: raise AdapterError("Repository identity missing")
    return {"provider":"vcu-scholars-compass","name":name,"base_url":VCU,"mode":"public metadata harvesting"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider",choices=["uva","vcu"])
    parser.add_argument("query",nargs="?",default="*")
    a=parser.parse_args()
    print(json.dumps(uva_search(a.query,1) if a.provider=="uva" else vcu_identify(),indent=2))
if __name__=="__main__": main()
