"""One bounded anonymous public API smoke through each actual generated MCP process.
All counters are QA, never adoption. Do not re-run after a throttle until eligible.
"""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path
from build import PROFILES, build

QUERIES = {"northwestern-prism":"data inventory", "yale-dataverse":"music dreams", "ucla-dataverse":"atmospheric rivers", "caltechdata":"caltechdata_api"}

def bucket(ms): return "lt250ms" if ms < 250 else "250-999ms" if ms < 1000 else "1-4.99s" if ms < 5000 else "5s_plus"

def run(key):
    profile = PROFILES[key]
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        root = Path(tmp) / profile["slug"]
        with subprocess.Popen(["node","scripts/server.mjs"],cwd=root,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            counter=0
            def call(method,params,operation=None):
                nonlocal counter
                counter+=1
                start=time.monotonic()
                p.stdin.write(json.dumps({"jsonrpc":"2.0","id":counter,"method":method,"params":params})+"\n")
                p.stdin.flush()
                reply=json.loads(p.stdout.readline())
                assert reply["id"]==counter and reply["jsonrpc"]=="2.0"
                result=reply.get("result",{})
                ok="error" not in reply and not result.get("isError")
                if operation:
                    msg=result.get("content",[{}])[0].get("text","") if not ok else ""
                    reason=("rate_limited" if "temporarily limited" in msg else "network" if "connect" in msg else "unavailable" if "could not be confirmed" in msg else "protocol" if "error" in reply else "tool_error") if not ok else "success"
                    print(json.dumps({"product":key,"phase":"api-smoke","traffic":"verified_qa","operation":operation,"outcome":reason,"latency":bucket((time.monotonic()-start)*1000)}),flush=True)
                    if reason=="rate_limited":
                        print(json.dumps({"product":key,"status":"cooldown","minimum_seconds":3600}),flush=True)
                if not ok: raise RuntimeError("tool rejected; stop this provider, no retry")
                return result
            try:
                call("initialize",{"protocolVersion":"2025-06-18"})
                listed=call("tools/list",{})["tools"]
                toolnames={profile["key"]+"_search",profile["key"]+"_record"}
                assert {t["name"] for t in listed}==toolnames
                assert all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in listed)
                def exact(identifier):
                    x=call("tools/call",{"name":profile["key"]+"_record","arguments":{"id":identifier}},"record")["structuredContent"]["record"]
                    assert x["id"].lower()==identifier.lower() and x["title"].strip()
                    assert x["url"].startswith("https://")
                    assert x["doi"].lower().startswith(("10.22002/" if key=="caltechdata" else profile["prefix"]+"/"))
                    return x
                record=exact(profile["example"])
                print(json.dumps({"product":key,"check":"exact","title":record["title"],"id":record["id"],"doi":record["doi"],"url":record["url"],"version":record.get("version")}),flush=True)
                found=call("tools/call",{"name":profile["key"]+"_search","arguments":{"query":QUERIES[key],"limit":3,"page":1}},"search")["structuredContent"]["records"]
                assert 0<len(found)<=3
                first=found[0]
                recovered=record if first["id"]==record["id"] else exact(first["id"])
                assert first["title"]==recovered["title"] and first["url"]==recovered["url"]
                print(json.dumps({"product":key,"check":"search_exact_identity","status":"PASS_LIVE_API","search_count":len(found),"id":first["id"],"title":first["title"],"url":first["url"]}),flush=True)
            finally:
                p.stdin.close()
                p.wait(timeout=5)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",choices=PROFILES)
    run(parser.parse_args().profile)
