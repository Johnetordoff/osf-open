import json,subprocess
base="https://open-scholarship-analytics.john-e-tordoff.workers.dev"
keys=json.loads(input())
def req(path,data=None,token=None):
    cfg=[]
    if token:cfg.append("header = "+json.dumps("Authorization: Bearer "+token))
    if data is not None:
        cfg.append('header = "Content-Type: application/json"')
        cfg.append('header = "Accept: application/json"')
        cfg.append('data = '+json.dumps(json.dumps(data,separators=(",",":"))))
    p=subprocess.run(["curl","-sS","--max-time","25","-w","\n%{http_code}","--config","-",base+path],input="\n".join(cfg)+"\n",capture_output=True,text=True)
    body,_,status=p.stdout.rpartition("\n")
    try:return int(status),json.loads(body)
    except: return int(status) if status.isdigit() else 0,None
status,body=req("/health");print("Health",status,body,flush=True)
print("Unauthenticated statistics:",req("/stats")[0],flush=True)
before=req("/stats?days=7",token=keys["READ_TOKEN"]);print("Authenticated statistics:",before[0],flush=True)
status,body=req("/mcp/chatgpt",{"jsonrpc":"2.0","id":1,"method":"tools/list"},keys["QA_TOKEN"]);print("Gateway tools/list:",status,len((body or {}).get("result",{}).get("tools",[])),flush=True)
status,body=req("/mcp/chatgpt",{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"osf_search","arguments":{"kind":"registration","query":"coastal","limit":1}}},keys["QA_TOKEN"]);print("Gateway QA tools/call:",status,"success:",bool(body and body.get("result") and not body["result"].get("isError")),flush=True)
status,body=req("/stats?days=7",token=keys["READ_TOKEN"]);print("Statistics after QA:",status,[(r["client"],r["attempts"],r["successes"],r["qa"]) for r in (body or {}).get("daily",[])],flush=True)
