"""Bounded anonymous metadata reads for explicitly selected public IDs only."""
import datetime as dt
import email.utils
import hashlib
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOTS={"crossref":"https://api.crossref.org/works/","datacite":"https://api.datacite.org/dois/",
       "github":"https://api.github.com/repos/"}
MAX=2000000
PROVIDER_PAUSE=1.25

def text(value,limit=400):
    if not isinstance(value,str): return ""
    return " ".join("".join(c for c in value if c.isprintable() or c.isspace()).split())[:limit]

def identifier(s,source):
    if source not in ROOTS or not isinstance(s,str) or not s.isascii() or len(s)>255: return None
    s=s.strip().lower()
    if source=="github":
        s=s.removeprefix("https://github.com/")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}/[a-z0-9_.-]{1,100}",s): return None
    else:
        s=re.sub(r"^(?:https://(?:dx\.)?doi\.org/|doi:\s*)","",s)
        if not re.fullmatch(r"10\.\d{4,9}/[-a-z0-9.;_()/:+]+",s,re.ASCII): return None
    return s if all(p not in ("",".","..") for p in s.split("/")) else None

def day(parts):
    if not isinstance(parts,list) or not parts or not isinstance(parts[0],list): return ""
    values=parts[0]
    if not 1<=len(values)<=3 or any(type(x)!=int for x in values): return ""
    try: return dt.date(*(values+[1]*(3-len(values)))).isoformat()[:[0,4,7,10][len(values)]]
    except (ValueError,OverflowError): return ""

def date(v):
    if not isinstance(v,dict): return ""
    return day(v.get("date-parts"))

def edge(kind,target):
    kind=re.sub("[^a-z]","",text(kind,70).lower())
    value=identifier(target,"crossref")
    return {"relation":kind,"doi":value} if kind and value else None

def rights(uri,label,scope,start=""):
    return {"uri":text(uri),"label":text(label,120),"scope":text(scope,80),"starts":start}

class EvidenceError(ValueError):
    pass

def facts(source,key,body):
    if not isinstance(body,dict): raise ValueError()
    rel,licenses,trials,people=[],[],[],[]
    access="unknown"
    partial=False
    if source=="crossref":
        m=body["message"]
        if body["status"]!="ok" or body["message-type"]!="work": raise EvidenceError("not a work record")
        if identifier(m["DOI"],source)!=key: raise EvidenceError("returned DOI differs from requested DOI")
        title=text((m.get("title") or [""])[0])
        typ=text(m["type"],80)
        if typ=="component" and not title:
            title="[Untitled component, verify the caption at source]"
        when=date(m.get("posted")) or date(m.get("published")) or date(m.get("issued"))
        for k,items in m.get("relation",{}).items():
            for item in items:
                if item.get("id-type")=="doi": rel.append(edge(k,item.get("id")))
        for item in m.get("license",[]):
            start=date(item.get("start"))
            licenses.append(rights(item.get("URL"),"",item.get("content-version"),start or ("invalid" if "start" in item else "")))
        for item in m.get("clinical-trial-number",[]):
            trial=text(item.get("clinical-trial-number")).upper()
            if re.fullmatch("NCT[0-9]{8}",trial): trials.append(trial)
        for item in m.get("author",[]):
            people.append(text(item.get("name")) or text(text(item.get("given"))+" "+text(item.get("family"))))
        publisher=text(m.get("publisher"))
    elif source=="datacite":
        obj=body["data"]
        m=obj["attributes"]
        if (obj.get("type")!="dois" or identifier(obj.get("id"),source)!=key
                or identifier(m["doi"],source)!=key or m["state"]!="findable"): raise ValueError()
        title=text((m.get("titles") or [{}])[0].get("title"))
        typ=text((m.get("types") or {}).get("resourceTypeGeneral"),80)
        when=day([[m.get("publicationYear")]])
        publisher=text(m.get("publisher"))
        for item in m.get("relatedIdentifiers",[]):
            if item.get("relatedIdentifierType")=="DOI":
                rel.append(edge(item.get("relationType"),item.get("relatedIdentifier")))
        for item in m.get("rightsList",[]):
            uri=text(item.get("rightsUri"))
            label=text(item.get("rights"))
            match=re.fullmatch(r"https?://purl\.org/coar/access_right/(c_[a-z0-9]+)/?",uri.lower())
            if match:
                state={"c_abf2":"open","c_16ec":"restricted","c_f1cf":"embargoed","c_14cb":"metadata-only"}.get(match[1],"unknown")
                access=state if access in ("unknown",state) else "conflict"
            else:
                licenses.append(rights(uri,label,"record"))
        people=[text(p.get("name")) for p in m.get("creators",[])]
    elif source=="github":
        if body.get("private") is not False or identifier(body["full_name"],source)!=key: raise ValueError()
        typ="Software repository"
        title=text(body["full_name"])
        publisher="GitHub"
        when=""
        access="public repository metadata"
        if body.get("archived") is True: access+=" (archived)"
        if body.get("disabled") is True: access="disabled"
        lic=body.get("license") or {}
        if lic: licenses.append(rights("",lic.get("spdx_id"),"repository"))
    else: raise ValueError()
    if not title or not typ: raise EvidenceError("missing title or resource type")
    partial=bool(None in rel or len(rel)>80 or len(licenses)>30)
    return dict(title=title,kind=typ,date=when,publisher=publisher,creators=list(filter(bool,people))[:5],
                creators_incomplete=len(people)>5 or not all(people) or not people,
                links=[x for x in rel[:80] if x and x["doi"]!=key],terms=licenses[:30],
                evidence_incomplete=partial,access=access,trials=sorted(set(trials))[:20])

class StopRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def get(url):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"OpenScholarship-Finder/0.1.0"})
    with urllib.request.build_opener(StopRedirect).open(req,timeout=22) as r:
        if r.geturl()!=url or r.status!=200: raise ValueError()
        data=r.read(MAX+1)
        if len(data)>MAX: raise ValueError()
        return data

def cooldown(headers):
    s=(headers or {}).get("Retry-After","")
    if re.fullmatch(r"[0-9]{1,10}",s): return {"seconds":int(s)}
    try: return {"until":email.utils.parsedate_to_datetime(s).isoformat()}
    except (TypeError,ValueError,OverflowError): return {"deadline":"unknown"}

def collect(items,fetch=get,wait=time.sleep):
    if not isinstance(items,list) or not 1<=len(items)<=12: raise ValueError()
    rows,seen,holds=[],{},{}
    # Each public provider has its own interval, measured from request completion.
    next_allowed={}
    calls=0
    for pos,item in enumerate(items,1):
        if not isinstance(item,dict) or set(item)-{"source","id","role","part","purpose"}: raise ValueError()
        if item.get("role","auto") not in ("auto","paper","data","code","supplement","protocol","preprint","registration","report"): raise ValueError()
        if item.get("part","whole") not in ("whole","figure","table","file","excerpt"): raise ValueError()
        if item.get("purpose","review") not in ("review","commercial","adapt","share"): raise ValueError()
        if not isinstance(item.get("source",""),str): raise ValueError()
    for pos,item in enumerate(items,1):
        provider=item.get("source","")
        key=identifier(item.get("id"),provider)
        row={"position":pos,"role":item.get("role","auto"),"part":item.get("part","whole"),
             "purpose":item.get("purpose","review"),"state":"unverified"}
        rows.append(row)
        if not key:
            row["reason"]="missing or unsupported public identifier"
            continue
        path=urllib.parse.quote(key,safe="/()")
        url=ROOTS[provider]+path
        row.update(id=key,source=provider,api=url,url=("https://github.com/" if provider=="github" else "https://doi.org/")+path)
        if url in seen:
            row.update(seen[url])
            continue
        if provider in holds:
            row["reason"]="skipped during provider hold"
            continue
        if provider in next_allowed:
            delay=next_allowed[provider]-time.monotonic()
            if delay>0: wait(delay)
        calls+=1
        detail={"checked_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
        try:
            raw=fetch(url)
            detail.update(http=200,sha256=hashlib.sha256(raw).hexdigest())
            detail.update(record=facts(provider,key,json.loads(raw.decode("utf-8"))),state="matched")
        except urllib.error.HTTPError as e:
            detail.update(http=e.code,reason="not found or not public" if e.code==404 else "provider stopped")
            if e.code!=404: holds[provider]={"http":e.code,**cooldown(e.headers)}
            e.close()
        except (OSError,http.client.HTTPException):
            detail["reason"]="transport unavailable"
            holds[provider]={"reason":"transport"}
        except EvidenceError as e:
            # One incomplete record says nothing about the provider. Go on to the next.
            detail["reason"]=str(e)
        except (ValueError,KeyError,IndexError,TypeError,AttributeError,RecursionError):
            detail["reason"]="response or identity could not be verified"
            holds[provider]={"reason":"invalid response"}
        next_allowed[provider]=time.monotonic()+PROVIDER_PAUSE
        row.update(detail)
        seen[url]={**detail,"duplicate_of":pos}
    return {"version":"0.1.0","calls":calls,"positions":len(rows),"holds":holds,"items":rows}
