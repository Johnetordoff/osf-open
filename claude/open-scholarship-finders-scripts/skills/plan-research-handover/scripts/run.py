"""Public metadata QA. No AI calls, accounts, writes or persistent analytics."""
import datetime as dt
import email.utils
import hashlib
import http.client
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

MODE = "continuity"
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
    x=x.strip().lower().removeprefix("https://doi.org/")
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
    require(isinstance(title,list) and title and text(title[0]))
    year=m.get("published",{}).get("date-parts",[[None]])[0][0]
    return dict(doi=doi,url="https://doi.org/"+urllib.parse.quote(doi,safe="/()"),title=text(title[0]),year=year if type(year)==int else None)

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
def evaluate(o,r,get):
    fields(o,"assets github")
    assets=o["assets"]
    require(type(assets)==list and 1<=len(assets)<=25)
    risks=[]
    for i,a in enumerate(assets,1):
        fields(a,"type institutional backup successor export_allowed persistent_id access_ends")
        require(a["type"] in ("data","code","paper","protocol","notebook","other"))
        for key in ["institutional","backup","successor","export_allowed","persistent_id"]:
            require(a.get(key) is None or type(a[key])==bool)
        end=day(a.get("access_ends"))
        require("access_ends" not in a or end)
        n=(end-TODAY).days if end else None
        checks=[]
        if a.get("export_allowed") is not True: checks.append("Do not copy. Confirm permissions and stewardship policy.")
        if a.get("institutional") is not False: checks.append("Check institutional access and expiry with the custodian.")
        if a.get("successor") is not True: checks.append("Obtain a named successor and test their authorized access.")
        if a.get("backup") is not True: checks.append("Verify an authorized backup and restoration plan.")
        if a.get("persistent_id") is not True: checks.append("Record an authorized persistent link or internal reference.")
        if n is not None: checks.append("Verify current access." if n<=0 else "Plan handoff before the supplied date.")
        priority="urgent" if n is not None and n<=30 else ("review" if checks else "reconfirm")
        risks.append(dict(position=i,asset=a["type"],days_remaining=n,priority=priority,actions=checks))
    risks.sort(key=lambda v:(v["days_remaining"] if v["days_remaining"] is not None else 10**9,v["position"]))
    result=dict(as_of=str(TODAY),plan=risks,repository=None,
                limits="Assessment of supplied flags only. No backups, access changes or transfers performed. Repository metadata does not prove preservation.")
    if "github" in o:
        repo=o["github"]
        require(type(repo)==str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}",repo) and repo.split("/")[1] not in (".",".."))
        # Preserve the validated local plan if the optional lookup fails.
        r["result"]=dict(result,repository_status="unverified")
        m=request(GH+repo,None,r,get)
        require(m["private"] is False and m["full_name"].casefold()==repo.casefold())
        result["repository"]=dict(repository=repo,archived=m.get("archived"),disabled=m.get("disabled"),last_push=text(m.get("pushed_at"),32))
    return result

if __name__=="__main__": sys.exit(main())
