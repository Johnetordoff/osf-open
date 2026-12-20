"""Read-only bounded repository diagnostics. QA metrics contain no user information."""
import json, time, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET
from pathlib import Path
P={x["key"]:x for x in json.loads(Path(__file__).with_name("r1_openaire_profiles.json").read_text())}
NS={"o":"http://www.openarchives.org/OAI/2.0/","dc":"http://purl.org/dc/elements/1.1/"}
def request(p,url,operation):
    t=time.monotonic(); status=None
    try:
        if urllib.parse.urlsplit(url).hostname != urllib.parse.urlsplit(p["host"]).hostname: raise ValueError("outside source")
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"IndependentResearchFinderQA/0.1 (public metadata validation)","Accept":"application/json,application/xml,text/xml"}),timeout=12) as f:
            status=f.status
            if urllib.parse.urlsplit(f.url).hostname != urllib.parse.urlsplit(url).hostname: raise ValueError("redirect outside repository")
            b=f.read(8_000_001)
            if len(b)>8_000_000: raise ValueError("oversize")
            if b"<!DOCTYPE" in b[:1024].upper(): raise ValueError("DOCTYPE rejected")
        return b
    except Exception as e:
        print(json.dumps({"product":p["key"],"operation":operation,"error":str(e)[:180]}),flush=True); raise
    finally:
        print(json.dumps({"product":p["key"],"operation":operation,"http_status":status,"latency_ms":round((time.monotonic()-t)*1000),"traffic":"verified_qa","phase":"direct_source_diagnostic"}),flush=True)
def dspace(p):
    root=p["host"].split("/home")[0].rstrip("/")+"/server/api"
    d=json.loads(request(p,root+"/discover/search/objects?query=research&size=3","search"))
    objs=d.get("_embedded",{}).get("searchResult",{}).get("_embedded",{}).get("objects",[])
    items=[x.get("_embedded",{}).get("indexableObject",{}) for x in objs]
    item=next(x for x in items if x.get("uuid") and x.get("name"))
    ident=item["uuid"]
    if not __import__("re").fullmatch(r"[0-9a-fA-F-]{36}",ident): raise ValueError("bad uuid")
    d=json.loads(request(p,root+"/core/items/"+ident,"lookup"))
    if d.get("uuid") != ident or not d.get("name"): raise ValueError("identity mismatch")
    print(json.dumps({"product":p["key"],"qualification":"search_and_exact_lookup","count":len(items),"id":ident,"title":d["name"],"handle":d.get("handle")}),flush=True)
def oai(p,path):
    base=p["host"].rstrip("/")+path
    d=ET.fromstring(request(p,base+"?verb=ListRecords&metadataPrefix=oai_dc","browse"))
    records=d.findall("o:ListRecords/o:record",NS)
    rec=next(r for r in records if r.findtext("o:header/o:identifier",namespaces=NS) and r.findtext(".//dc:title",namespaces=NS))
    ident=rec.findtext("o:header/o:identifier",namespaces=NS)
    d=ET.fromstring(request(p,base+"?"+urllib.parse.urlencode({"verb":"GetRecord","metadataPrefix":"oai_dc","identifier":ident}),"lookup"))
    rec=d.find("o:GetRecord/o:record",NS)
    if rec is None or rec.findtext("o:header/o:identifier",namespaces=NS)!=ident or not rec.findtext(".//dc:title",namespaces=NS): raise ValueError("identity mismatch")
    print(json.dumps({"product":p["key"],"qualification":"browse_and_exact_lookup_only","count":len(records),"id":ident,"title":rec.findtext(".//dc:title",namespaces=NS),"links": [s.text for s in rec.findall(".//dc:identifier",NS)][:3]}),flush=True)
def discover(p,path):
    root=p["host"].split("/esploro")[0].rstrip("/")
    d=ET.fromstring(request(p,root+path,"discovery"))
    links=[x.text for x in d.iter() if x.tag.endswith("}loc") and x.text and urllib.parse.urlsplit(x.text).hostname==urllib.parse.urlsplit(root).hostname]
    print(json.dumps({"product":p["key"],"qualification":"discovery_only","matching_links":len(links),"sample":links[:2]}),flush=True)
for key in P:
    p=P[key]
    try:
        if key in ("005","016"): dspace(p)
        elif key in ("021","033","042","046"): oai(p,"/do/oai/")
        elif key=="007": oai(p,"/oai/request")
        elif key in ("009","022"): discover(p,"/view/google/siteindex.xml")
        elif key=="025": discover(p,"/.well-known/resourcesync")
    except Exception as e:
        print(json.dumps({"product":key,"qualification":"failed","reason":str(e)[:180]}),flush=True)
    time.sleep(1)
