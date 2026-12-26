"""Public metadata QA. No AI calls, accounts, writes or persistent analytics."""
import datetime as dt
import email.utils
import hashlib
from heapq import nsmallest
import http.client
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

MODE = "conflicts"
CR="https://api.crossref.org/works"
GRANTS="https://api.grants.gov/v1/api/search2"
GH="https://api.github.com/repos/"
TODAY=dt.datetime.now(dt.timezone.utc).date()
def require(ok):
    if not ok: raise ValueError()
def text(v,n=350):
    return " ".join("".join(c for c in v if c.isprintable() or c.isspace()).split())[:n] if type(v)==str else ""
def norm(v):
    return " ".join(unicodedata.normalize("NFKC",v).casefold().split())
def ident(x):
    if type(x)!=str or not x.isascii() or len(x)>250: return ""
    x=re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)","",x.strip().lower())
    if not re.fullmatch(r"10\.[0-9]{4,9}/[a-z0-9_./;()+:-]+",x) or any(s in ("",".","..") for s in x.split("/")): return ""
    return x
def topic(x):
    require(type(x)==str and len(x)<=75 and len(x.strip())>=3 and re.fullmatch(r"[\w][\w \-']+",x) and len(x.split())<=8)
    return x.strip()
def names(v):
    require(type(v)==list and len(v)<=15 and all(type(n)==str and 1<=len(n)<=140 and text(n) for n in v))
    return sorted({norm(n) for n in v})
def fields(o,allowed):
    require(isinstance(o,dict) and not (o.keys()-set(allowed.split())))
def day(v):
    for fmt in ("%Y-%m-%d","%m/%d/%Y"):
        try: return dt.datetime.strptime(v,fmt).date()
        except (TypeError,ValueError): pass
    return None

class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def fetch(url,data):
    headers={"User-Agent":"OpenScholarship-Finders/0.1.0","Accept":"application/json"}
    if data is not None: headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=data,headers=headers)
    with urllib.request.build_opener(NoFollow).open(req,timeout=20) as r:
        require(r.status==200 and r.geturl()==url)
        raw=r.read(2_000_001)
        require(len(raw)<=2_000_000)
        return raw

def request(url,data,receipt,get):
    receipt.update(checked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),requests=1)
    try:
        raw=get(url,data)
        receipt.update(http=200,sha256=hashlib.sha256(raw).hexdigest())
        doc=json.loads(raw.decode("utf-8"))
        require(type(doc)==dict)
        return doc
    except urllib.error.HTTPError as e:
        receipt["http"]=e.code
        delay=(e.headers or {}).get("Retry-After","")
        e.close()
        if re.fullmatch("[0-9]{1,10}",delay): receipt["retry_after_seconds"]=int(delay)
        elif delay:
            try: receipt["retry_after_until"]=email.utils.parsedate_to_datetime(delay).isoformat()
            except (ValueError,TypeError,OverflowError): pass
        raise

def work(m,key=""):
    doi=ident(m.get("DOI"))
    require(doi and (not key or doi==key))
    title=m.get("title")
    require(isinstance(title,list) and title)
    title=text(title[0])
    require(title)
    # Publication date is optional. A missing year does not invalidate the DOI.
    published=m.get("published")
    parts=published.get("date-parts") if isinstance(published,dict) else None
    first=parts[0] if isinstance(parts,list) and parts else None
    year=first[0] if isinstance(first,list) and first else None
    return dict(doi=doi,url="https://doi.org/"+urllib.parse.quote(doi,safe="/()"),title=title,year=year if type(year)==int else None)

def exact(doi,receipt,get):
    key=ident(doi)
    require(key)
    j=request(CR+"/"+urllib.parse.quote(key,safe="/()"),None,receipt,get)
    require(j["status"]=="ok" and j["message-type"]=="work")
    m=j["message"]
    return work(m,key),m

def execute(o,get=fetch):
    r=dict(product=MODE,version="0.1.0",requests=0)
    try:
        r["result"]=evaluate(o,r,get)
        r["status"]="processed"
    except urllib.error.HTTPError as e:
        r.update(status="unverified",reason="Not found or unavailable. Verify the public ID." if e.code==404 else "Provider stopped. Respect Retry-After and shared holds. No automatic retry.")
    except (OSError,http.client.HTTPException):
        r.update(status="unverified",reason="Connection unavailable. Stop and check provider availability later.")
    except (TypeError,KeyError,AttributeError,IndexError,ValueError,OverflowError,RecursionError):
        r.update(status="unverified",reason="Unverified response shape or ID. Check the public source." if r["requests"] else "Invalid input. See the example, allowed fields and limits in the guide.")
    return r

def main():
    if sys.argv[1:]!=["--check"]: sys.exit("Use --check and a JSON object on standard input.")
    try:
        buf=sys.stdin.buffer.read(32769)
        require(len(buf)<=32768)
        obj=json.loads(buf.decode("utf-8"))
    except (RecursionError,ValueError):
        sys.exit("Use one UTF-8 JSON object up to 32 KiB.")
    r=execute(obj)
    print(json.dumps(r,indent=2,ensure_ascii=True))
    return 0 if r["status"]=="processed" else 2
def display_names(values):
    return [name[:140] for name in nsmallest(30,values)]

def evaluate(o,r,get):
    fields(o,"doi funding affiliations interests")
    groups={k:set(names(o.get(k,[]))) for k in ("funding","affiliations","interests")}
    require("doi" in o or any(groups.values()))
    ref=None
    provenance={}
    if "doi" in o:
        ref,m=exact(o["doi"],r,get)
        affiliations=(a for author in m.get("author",[]) for a in author.get("affiliation",[]))
        for group,array in (("funding",m.get("funder",[])),("affiliations",affiliations)):
            # Compare full names. Shorten only the strings shown in the report.
            mentioned=set()
            for item in array:
                value=item.get("name")
                if isinstance(value,str) and value:
                    name=norm(text(value,len(value)))
                    if name: mentioned.add(name)
            groups[group].update(mentioned)
            provenance[group]=display_names(mentioned)
    funding,affiliations,interests=groups["funding"],groups["affiliations"],groups["interests"]
    shared=(funding & affiliations) | (funding & interests) | (affiliations & interests)
    overlap=[dict(organization=org[:140],fields=[k for k in groups if org in groups[k]])
             for org in nsmallest(30,shared)]
    return dict(work=ref,registry_organizations=provenance,organizations_by_field={k:display_names(v) for k,v in groups.items()},
                organization_lists_truncated=any(len(v)>30 for v in groups.values()),matching_names=overlap,
                missing_evidence=[k for k,v in groups.items() if not v],
                next="Compare the actual disclosure, author affiliations, grants and sponsor role. Check abbreviations manually.",
                caution="Only exact normalized organization names are compared. Interests come only from selected public disclosures. No overlap or missing statement establishes either a conflict or its absence.")

if __name__=="__main__": sys.exit(main())
