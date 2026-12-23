"""Read-only Crossref notice check. Accept only selected public identifiers via stdin."""
import argparse
import collections
import datetime as dt
import email.utils
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = "https://api.crossref.org/works/"
LIMIT = 2_000_000
DOI = re.compile(r"10\.[0-9]{4,9}/[-A-Za-z0-9._;()/+:]+", re.ASCII)
PREFIX = re.compile(r"^(?:https://(?:dx\.)?doi\.org/|doi:\s*)", re.I | re.ASCII)
ACTIONS = {
    "retraction": "Check the retraction before relying on this work. Review every claim it supports.",
    "withdrawal": "Check the withdrawal and whether a replacement exists.",
    "expression-of-concern": "Read the concern and check for a subsequent resolution.",
    "correction": "Read the correction and compare the passages or results you cite.",
    "manual-review": "Inspect all linked notices and the publisher's current version.",
    "notice": "This item updates another work. Confirm which item you intended to cite.",
    "no-linked-notice": "No incoming notice found in this Crossref record. Coverage is incomplete.",
}
TYPES = {"erratum":"correction", "corrigendum":"correction", "correction":"correction",
         "expression-of-concern":"expression-of-concern", "retraction":"retraction",
         "withdrawal":"withdrawal"}
def canonical(value):
    if not isinstance(value,str) or not value.isascii() or len(value)>300:
        return None
    s = PREFIX.sub("",value.strip()).lower()
    if not DOI.fullmatch(s) or any(x in ("", ".", "..") for x in s.split("/")):
        return None
    return s

def path(doi):
    return urllib.parse.quote(doi,safe="/()")

def link(doi):
    return "https://doi.org/"+path(doi) if doi else None

def clean(s,limit=512):
    if not isinstance(s,str):
        return ""
    return " ".join("".join(c for c in s if c.isprintable() or c.isspace()).split())[:limit]

# Title cues alone warrant manual review, never a confirmed retraction.
NOTICE_PREFIX = re.compile(
    r"^(?:[\[【«(（]\s*)?(?:(?:retract(?:ion|ed)|withdrawn|erratum|correction|corrigendum|expression of concern"
    r"|rétractation|avis de (?:rétractation|retrait)|rectificatif|expression de préoccupation"
    r"|retractación|aviso de retractación|fe de erratas|corrección|expresión de preocupación"
    r"|ретракция|отзыв статьи|отозвано|исправление|выражение обеспокоенности"
    r"|سحب المقالة|سحب المقال|إشعار (?:بسحب|سحب|تصحيح)|تصحيح|تعبير عن القلق)\b"
    r"|撤稿|撤回声明|撤回聲明|更正声明|更正聲明|勘误|勘誤|关注声明|關注聲明|更正(?=[:：\s】]))",
    re.I)

def interpret(doi, obj):
    if (not isinstance(obj,dict) or obj.get("status")!="ok" or obj.get("message-type")!="work"
            or not isinstance(obj.get("message"),dict)):
        raise ValueError()
    m = obj["message"]
    if canonical(m.get("DOI"))!=doi:
        raise ValueError()
    title = m.get("title",[])
    if not isinstance(title,list):
        raise ValueError()
    title = clean(title[0]) if title else ""
    def links(key):
        entries = m.get(key,[])
        if not isinstance(entries,list) or len(entries)>100:
            raise ValueError()
        result=[]
        for e in entries:
            if not isinstance(e,dict):
                raise ValueError()
            kind = clean(e.get("type"),80).lower().replace("_","-").replace(" ","-")
            target = canonical(e.get("DOI"))
            when = e.get("updated")
            date = clean(when.get("date-time"),40) if isinstance(when,dict) else ""
            result.append(dict(type=kind or "unspecified",doi=target,url=link(target),
                               source=clean(e.get("source"),80) or "unspecified",updated=date or None))
        return result
    incoming,outgoing = links("updated-by"),links("update-to")
    flags={TYPES.get(e["type"],"manual-review") for e in incoming}
    if incoming:
        status = next(iter(flags)) if len(flags)==1 else "manual-review"
        if "retraction" in flags and flags <= {"correction","expression-of-concern","retraction"}:
            status="retraction"
    elif outgoing:
        status="notice"
    elif not title or NOTICE_PREFIX.match(title):
        status="manual-review"
    else:
        status="no-linked-notice"
    if any(e["doi"] in (None,doi) for e in incoming+outgoing):
        status="manual-review"
    return dict(title=title,status=status,action=ACTIONS[status],received=incoming,updates=outgoing,
                notice_types=sorted({e["type"] for e in incoming}))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def fetch(doi):
    if not doi or canonical(doi)!=doi:
        raise ValueError()
    request=urllib.request.Request(ROOT+path(doi),headers={
        "Accept":"application/json", "User-Agent":"OpenScholarship-NoticeCheck/0.1.0"})
    with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
        if response.status!=200 or response.geturl()!=request.full_url:
            raise ValueError()
        raw=response.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError()
        return raw

def unknown(reason,action):
    return dict(status="unverified",reason=reason,action=action)

def check(values,lookup=fetch,wait=time.sleep):
    if not isinstance(values,list) or not 1<=len(values)<=50:
        raise ValueError()
    seen,results={},[]
    calls=0
    hold=None
    for i,value in enumerate(values,1):
        doi=canonical(value)
        if not doi:
            results.append(dict(position=i,doi=None,**unknown("unsupported-input","Supply a public DOI or HTTPS doi.org link only.")))
            continue
        if doi in seen:
            results.append(dict(position=i,duplicate_of=seen[doi]["position"],doi=doi,status=seen[doi]["status"]))
            continue
        encoded=path(doi)
        row=dict(position=i,doi=doi,url="https://doi.org/"+encoded,metadata=ROOT+encoded)
        results.append(row)
        seen[doi]=row
        if hold:
            row.update(unknown("batch-paused","Not requested. Respect the provider hold before trying later."))
            continue
        if calls:
            wait(1.2)
        calls+=1
        row["requested_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            raw=lookup(doi)
            row.update(http=200,sha256=hashlib.sha256(raw).hexdigest())
            row.update(interpret(doi,json.loads(raw.decode("utf-8"))))
        except urllib.error.HTTPError as error:
            code=error.code
            row["http"]=code
            retry=error.headers.get("Retry-After") if error.headers else None
            error.close()
            if code==404:
                row.update(unknown("not-indexed","Verify the DOI and check the publisher separately."))
            else:
                hold={"http":code,"position":i}
                if retry:
                    try:
                        if re.fullmatch("[0-9]{1,10}",retry):
                            hold["retry_after_seconds"]=int(retry)
                        else:
                            hold["retry_after_date"]=email.utils.parsedate_to_datetime(retry).isoformat()
                    except (TypeError,ValueError,OverflowError):
                        pass
                row.update(unknown("provider-stop","Stop. Honor any Retry-After and shared cooldown. No automatic retry."))
        except (OSError,http.client.HTTPException):
            hold={"position":i,"reason":"transport"}
            row.update(unknown("transport","Check network availability before a later run."))
        except (ValueError,RecursionError):
            row.update(unknown("invalid-response","Check the publisher directly. Metadata or identifier could not be verified."))
    return dict(version="0.1.0",source="Crossref REST API",unique_dois=len(seen),requests=calls,
                positions=len(results),hold=hold,counts_by_position=dict(collections.Counter(r["status"] for r in results)),
                caveat="Only linked Crossref notices were checked. No result establishes validity or clearance.",
                results=results)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-dois",action="store_true",required=True,help="send validated identifiers to Crossref")
    parser.parse_args()
    try:
        buf=sys.stdin.buffer.read(32769)
        if len(buf)>32768:
            raise ValueError()
        values=json.loads(buf.decode("utf-8"))
        if not isinstance(values,list) or not 1<=len(values)<=50:
            raise ValueError()
    except (ValueError,RecursionError):
        sys.exit("Provide one JSON array of 1 to 50 public DOI strings, up to 32 KiB.")
    report=check(values)
    print(json.dumps(report,indent=2,ensure_ascii=True))
    return 2 if "unverified" in report["counts_by_position"] else 0

if __name__=="__main__":
    sys.exit(main())
