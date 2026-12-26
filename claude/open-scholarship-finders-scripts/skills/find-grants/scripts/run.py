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

MODE = "funding"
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
    fields(o,"topic after applicant")
    q=topic(o["topic"])
    after=day(o.get("after",TODAY.isoformat()))
    require(after and after>=TODAY)
    applicant=o.get("applicant","")
    if "applicant" in o: topic(applicant)
    data=json.dumps({"keyword":q,"oppStatuses":"posted","rows":10},ensure_ascii=False).encode()
    j=request(GRANTS,data,r,get)
    require(j.get("errorcode",0) in (0,"0") and j["data"].get("oppHits") is not None)
    hits=j["data"]["oppHits"]
    require(isinstance(hits,list))
    out=[]
    skipped=0
    page=hits[:10]
    for h in page:
        if not isinstance(h,dict) or type(h.get("id")) not in (int,str):
            skipped+=1
            continue
        key=str(h["id"])
        title=text(h.get("title"))
        if not re.fullmatch("[0-9]{1,12}",key) or not title:
            skipped+=1
            continue
        close=day(h.get("closeDate"))
        status=text(h.get("oppStatus")).casefold()
        if status!="posted" or (close and close<after): continue
        out.append({"number":text(h.get("number")),"title":title,"agency":text(h.get("agencyName") or h.get("agencyCode")),
                    "close":str(close) if close else None,"source":"https://www.grants.gov/search-results-detail/"+key,
                    "deadline_check":"verify time and amendments" if close else "deadline unknown"})
    require(not page or skipped<len(page))
    out.sort(key=lambda x:x["close"] or "~")
    return {"examined":len(page),"invalid_metadata":skipped,"candidates":out,"eligible":None,
            "next":"Compare your selected applicant type with each official notice. Check cost sharing, registration and deadlines." if applicant else "Check eligibility, registration and deadline with the agency.",
            "scope":"First page of posted US federal opportunities. Date filter is inclusive. Missing deadlines require manual review."}

if __name__=="__main__": sys.exit(main())
