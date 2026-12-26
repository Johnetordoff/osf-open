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

MODE = "negative"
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
    require(type(x)==str)
    x=x.replace("\u2019","'").strip()  # Phones and word processors type a curly apostrophe.
    require(3<=len(x)<=75 and re.fullmatch(r"[\w][\w \-',&()+]+",x) and len(x.split())<=8)
    return x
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

# Keys match the existing JSON enum. Only the selected value leaves the device.
TERMS = {
    "en": ("null results", "no association", "no significant difference"),
    "ar": ("نتائج سلبية", "لا يوجد ارتباط", "لا يوجد فرق ذو دلالة إحصائية"),
    "zh": ("阴性结果", "无关联", "无显著差异"),
    "fr": ("résultats nuls", "absence d'association", "aucune différence significative"),
    "ru": ("нулевые результаты", "отсутствие связи", "нет значимых различий"),
    "es": ("resultados nulos", "sin asociación", "sin diferencias significativas"),
}
SIGNAL = re.compile(
    r"\b(?:null (?:results?|findings?|effects?)|(?:results?|findings?|effects?) (?:(?:was|were|is|are) )?null"
    r"|(?<!-)negative (?:results?|findings?)"
    r"|no (?:(?:statistically )?significant |clear |overall |clinical |added )?(?:associations?|differences?|effects?|benefits?|improvements?"
    r"|impact|influence|changes?|reductions?|advantages?|relationships?|correlations?)"
    r"|(?:fails?|failed|failure) to (?:find|detect|show|reduce|improve|prevent|increase|affect|support|confirm|demonstrate)"
    r"|(?:does|do|did) not (?:significantly )?(?:affect|alter|change|reduce|increase|improve|prevent|predict|influence|enhance|protect|lower|differ|modify)"
    r"|not (?:significantly )?(?:associated|related|effective|superior|beneficial)|ineffective(?:ness)?|unrelated to"
    r"|non[- ]?significant|lack of (?:an? )?(?:association|effect|efficacy|benefit)|no evidence (?:of|for)"
    r"|absence of (?:an? )?(?:effect|association|benefit)"
    r"|résultats? (?:nuls?|négatifs?)|absence d['’](?:association|effet)|aucune (?:association|différence significative)"
    r"|resultados? (?:nulos?|negativos?)|(?:sin|no hay) (?:asociación|diferencias? significativas?)|ausencia de asociación"
    r"|(?:нулевые|отрицательные) результаты|отсутствие (?:связи|эффекта)|нет значимых различий|значимых различий не (?:выявлено|обнаружено)"
    r"|(?:ال)?نتائج (?:ال)?(?:سلبية|صفرية)|لا يوجد (?:ارتباط|فرق (?:ذو دلالة إحصائية|معنوي))|عدم وجود (?:ارتباط|فروق ذات دلالة إحصائية))\b"
    r"|阴性结果|陰性結果|零结果|零結果|无关联|無關聯|无显著差异|無顯著差異|差异无统计学意义|差異無統計學意義", re.I)
COMMENTARY = re.compile(
    r"\b(?:publishing|publication|role of|impact of|interpreting|power to|importance of|evaluation of"
    r"|publication des|interprétation des|publicación de|interpretación de|публикация|интерпретация|نشر النتائج|تفسير النتائج)\b"
    r"|发表偏倚|發表偏倚|结果的发表|結果的發表|结果的解读|結果的解讀", re.I)

def execute(o,get=fetch,language="en"):
    r=dict(product=MODE,version="0.1.0",requests=0)
    try:
        require(type(language)==str and language in TERMS)
        r["result"]=evaluate(o,r,get,language)
        r["status"]="processed"
    except urllib.error.HTTPError as e:
        r.update(status="unverified",reason="Not found or unavailable. Verify the public ID." if e.code==404 else "Provider stopped. Respect Retry-After and shared holds. No automatic retry.")
    except (OSError,http.client.HTTPException):
        r.update(status="unverified",reason="Connection unavailable. Stop and check provider availability later.")
    except (TypeError,KeyError,AttributeError,IndexError,ValueError,OverflowError,RecursionError):
        r.update(status="unverified",reason="Unverified response shape or ID. Check the public source." if r["requests"] else "Invalid input. See the example, allowed fields and limits in the guide.")
    return r

def main():
    args=sys.argv[1:]
    if args==["--check"]:
        language="en"
    elif len(args)==3 and args[:2]==["--check","--language"] and args[2] in TERMS:
        language=args[2]
    else:
        sys.exit("Use --check [--language ar|zh|en|fr|ru|es] and a JSON object on standard input.")
    try:
        buf=sys.stdin.buffer.read(32769)
        require(len(buf)<=32768)
        obj=json.loads(buf.decode("utf-8"))
    except (RecursionError,ValueError):
        sys.exit("Use one UTF-8 JSON object up to 32 KiB.")
    r=execute(obj,language=language)
    print(json.dumps(r,indent=2,ensure_ascii=True))
    return 0 if r["status"]=="processed" else 2
def flag(w,q=""):
    s=re.sub(r'["\u201c\u201d\u00ab\u00bb]',"",w["title"])  # Titles often put a word such as null in quotes.
    hit=SIGNAL.search(s)
    background=bool(COMMENTARY.search(s))
    # Crossref also returns papers about null results in general. Say when no topic word is in the title.
    words=[t for t in norm(q).split() if len(t)>2 or not t.isascii()]
    return dict(**w,title_signal=hit.group() if hit else None,
                topic_in_title=any(t in norm(s) for t in words) if words else None,screen_as="possible discussion or methods" if background else "needs outcome review",cites_selected_doi=None,
                review="Read methods and outcomes before classification. A title or reference alone is insufficient.")
def evaluate(o,r,get,language="en"):
    fields(o,"topic doi original phrase")
    require("phrase" not in o or (MODE=="negative" and "topic" in o and o["phrase"] in ("null results","no association","no significant difference")))
    require(("doi" in o)^("topic" in o))
    original=ident(o.get("original"))
    require("original" not in o or (original and MODE=="replications"))
    if "doi" in o:
        w,m=exact(o["doi"],r,get)
        return flag(w)
    q=topic(o["topic"])
    phrase=TERMS[language][TERMS["en"].index(o.get("phrase","null results"))]
    url=CR+"?"+urllib.parse.urlencode({"query.title":q+" "+phrase,"rows":8,"select":"DOI,title,published"})
    j=request(url,None,r,get)
    require(j["status"]=="ok" and j["message-type"]=="work-list")
    items=j["message"]["items"]
    require(type(items)==list and len(items)<=8)
    leads={}
    skipped=0
    for m in items:
        try: w=work(m)
        except (ValueError,KeyError,AttributeError): skipped+=1; continue
        f=flag(w,q)
        if f["title_signal"] and w["doi"]!=original:
            leads[w["doi"]]=f
    require(not items or skipped<len(items))
    # On-topic titles first. Relevance order is kept within each group.
    found=sorted(leads.values(),key=lambda f:f["topic_in_title"] is False)
    return {"examined":len(items),"invalid_metadata":skipped,"candidates":found,
            "next":"Select a candidate DOI for an exact check. Review samples, procedures and independence." if MODE=="replications" else "Check estimates, intervals, power and outcome definitions. A null result does not establish no effect.",
            "limits":"One relevance-ranked page. Title clues can describe methods or commentary. References, if deposited, are checked only in exact mode."}

if __name__=="__main__": sys.exit(main())
