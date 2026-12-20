"""Read-only InvenioRDM interoperability: fixed, explicitly selected repository origins."""
import argparse, json, re
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from zenodo import NoRedirect, AdapterError, MAX_BYTES

HOSTS={"zenodo-sandbox":"sandbox.zenodo.org","ultraviolet":"ultraviolet.library.nyu.edu"}

def base(provider):
    if provider not in HOSTS:
        raise ValueError("Unknown repository")
    return "https://"+HOSTS[provider]+"/api/records"

def get_json(url):
    req=Request(url,method="GET",headers={"Accept":"application/json",
        "User-Agent":"OSF-Open-InvenioRDM/0.1 (+https://github.com/Johnetordoff/osf-open)"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=15) as r:
            data=r.read(MAX_BYTES+1)
    except HTTPError as e:
        raise AdapterError(f"Repository HTTP {e.code}; no automatic retry") from None
    except (URLError,OSError,TimeoutError):
        raise AdapterError("Repository connection failed") from None
    if len(data)>MAX_BYTES: raise AdapterError("Response too large")
    try: return json.loads(data)
    except (ValueError,UnicodeError): raise AdapterError("Invalid JSON") from None

def valid_id(provider, value):
    if not isinstance(value,str): return False
    pattern=r"[0-9]{1,20}" if provider=="zenodo-sandbox" else r"[a-zA-Z0-9-]{1,64}"
    return bool(re.fullmatch(pattern,value))

def normalize(provider, record):
    origin=base(provider)
    if not isinstance(record,dict): raise AdapterError("Invalid record")
    if type(record.get("id")) not in (str, int):
        raise AdapterError("Invalid record ID")
    value=str(record["id"]); m=record.get("metadata")
    if not valid_id(provider,value) or not isinstance(m,dict): raise AdapterError("Invalid record identity or metadata")
    if not isinstance(m.get("title"), str) or not m["title"].strip():
        raise AdapterError("Missing record title")
    if not isinstance(m.get("creators", []), list):
        raise AdapterError("Invalid creator metadata")
    people=[]
    for c in m.get("creators",[]):
        if not isinstance(c,dict): continue
        p=c.get("person_or_org",{})
        name=c.get("name") or (p.get("name") if isinstance(p,dict) else None)
        if isinstance(name,str): people.append(name)
    pids=record.get("pids",{})
    pid = pids.get("doi") if isinstance(pids, dict) else None
    published = pid.get("identifier") if isinstance(pid, dict) else None
    dois = [d for d in (record.get("doi"), m.get("doi"), published) if d is not None]
    if (any(not isinstance(d, str) or not re.fullmatch(r"10\.[0-9]+/[^\s\x00-\x1f\x7f?#%<>\\]+", d)
            or any(part in ("", ".", "..") for part in d.split("/")[1:]) for d in dois)
            or len({d.casefold() for d in dois}) > 1):
        raise AdapterError("Invalid or conflicting record DOI")
    doi = dois[0] if dois else None
    return {"provider":provider,"id":value,"source":origin.replace("/api/records","/records")+"/"+value,
        "title":m.get("title"),"doi":doi,"creators":people,"publication_date":m.get("publication_date")}

def fetch(provider,identifier,transport=get_json):
    origin=base(provider)
    if not valid_id(provider,identifier): raise ValueError("Invalid repository record ID")
    row=normalize(provider,transport(origin+"/"+identifier))
    if row["id"]!=identifier: raise AdapterError("Returned ID differs")
    return row

def search(provider,query,size=5,transport=get_json):
    origin=base(provider)
    if not isinstance(query,str) or not query.strip() or len(query)>300 or type(size) is not int or not 1<=size<=25:
        raise ValueError("Invalid public query or result limit")
    d=transport(origin+"?"+urlencode({"q":query,"size":size}))
    h=d.get("hits") if isinstance(d,dict) else None
    if not isinstance(h, dict) or not isinstance(h.get("hits"), list) or len(h["hits"]) > size:
        raise AdapterError("Unexpected search response")
    return [normalize(provider,v) for v in h["hits"]]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider",choices=HOSTS)
    parser.add_argument("action",choices=["fetch","search"])
    parser.add_argument("value")
    args=parser.parse_args()
    try: result=fetch(args.provider,args.value) if args.action=="fetch" else search(args.provider,args.value)
    except (ValueError,AdapterError) as e: parser.exit(1,str(e)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
