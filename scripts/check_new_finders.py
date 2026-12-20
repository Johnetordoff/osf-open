"""Provenance, validation, negative and recovery cases for the new standalone Finders."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent.parent
FIXTURE=ROOT/"scripts/new_finders_fixture.mjs"

def rpc(n, method, **params):
    return json.dumps(dict(jsonrpc="2.0", id=n, method=method, params=params))+"\n"

def run(case):
    provider, scenario, operation, args, expect, calls = case
    slug=provider.replace("_","-")
    package=ROOT/"plugins"/("finder-for-"+slug)
    request = rpc(1,"initialize",protocolVersion="2025-06-18")+rpc(2,"tools/list")
    request += rpc(3,"tools/call",name=provider+"_"+operation,arguments=args)
    if scenario in ("rate","unavailable"):
        request += rpc(4,"tools/call",name=provider+"_"+operation,arguments=args)
    p=subprocess.run(["node","--import",str(FIXTURE),"scripts/server.mjs"],cwd=package,
       input=request,text=True,capture_output=True,timeout=15,check=True,
       env={**os.environ,"FINDER_FIXTURE":scenario})
    replies=[json.loads(x) for x in p.stdout.splitlines()]
    assert replies[0]["result"]["serverInfo"]["version"]=="1.0.0"
    assert len(replies[1]["result"]["tools"])==2
    assert all(x["annotations"]["readOnlyHint"] for x in replies[1]["result"]["tools"])
    result=replies[2]["result"]
    if expect=="error":
        assert result.get("isError") is True,(case,result)
    elif expect=="empty":
        assert result["structuredContent"]["count"]==0
    else:
        output=result["structuredContent"]
        hit=output["record"] if operation=="record" else output["records"][0]
        assert hit["title"]=="Test citation" and hit["source"],(case,hit)
        assert hit["id"]==expect,(case,hit)
    if scenario in ("rate","unavailable"):
        assert replies[3]["result"]["isError"] is True
    assert p.stderr.count("REQUEST")==calls,(case,p.stderr)
    return f"{provider} {scenario} {operation}: pass"

def check():
    a="arxiv";p="pubmed_central"
    ar={"id":"1706.03762"};pm={"id":"PMC7840891"}
    aq={"query":"attention","limit":1};pq={"query":"cell biology","limit":1}
    cases=[
      (a,"ok","record",ar,"10.48550/arxiv.1706.03762",1),
      (a,"ok","record",{"id":"https://doi.org/10.48550/arXiv.1706.03762"},"10.48550/arxiv.1706.03762",1),
      (a,"ok","search",aq,"10.48550/arxiv.1706.03762",1),
      (a,"empty","search",aq,"empty",1),
      (a,"bad-id","record",ar,"error",1),
      (a,"bad-client","record",ar,"error",1),
      (a,"private","record",ar,"error",1),
      (a,"ok","record",{"id":"1706.03762v7"},"error",0),
      (a,"ok","record",{"id":"https://example.invalid/1706.03762"},"error",0),
      (a,"ok","search",{"query":"attention","limit":11},"error",0),
      (a,"rate","record",ar,"error",1),
      (a,"redirect","record",ar,"error",1),
      (p,"ok","record",pm,"PMC7840891",1),
      (p,"ok","record",{"id":"https://pmc.ncbi.nlm.nih.gov/articles/PMC7840891/"},"PMC7840891",1),
      (p,"ok","search",pq,"PMC7840891",2),
      (p,"empty","search",pq,"empty",1),
      (p,"bad-search","search",pq,"error",1),
      (p,"bad-id","record",pm,"error",1),
      (p,"bad-pmc","record",pm,"error",1),
      (p,"ok","record",{"id":"7840891"},"error",0),
      (p,"ok","search",{"query":"password=secret"},"error",0),
      (p,"unavailable","search",pq,"error",1),
      (p,"redirect","record",pm,"error",1),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(run,cases):
            print(result)
    print(f"{len(cases)} standalone finder regressions passed")

if __name__=="__main__":
    check()
