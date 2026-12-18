"""Read-only public Registry regression probe; uses only synthetic health-check traffic."""
import json
import subprocess
from urllib.parse import urlparse
BASE = "https://open-scholarship-analytics.john-e-tordoff.workers.dev"
def request(method, params, rpc_id):
    msg = {"jsonrpc":"2.0","id":rpc_id,"method":method,"params":params}
    result = subprocess.run(["curl","-fsS","--max-time","25","-A","OSF-regression-healthcheck/1.0","-H","Content-Type: application/json","-H","Accept: application/json, text/event-stream","-H","MCP-Protocol-Version: 2025-11-25","--data-binary",json.dumps(msg),BASE+"/mcp/registry"],check=True,capture_output=True,text=True)
    obj=json.loads(result.stdout)
    assert obj["jsonrpc"]=="2.0" and obj["id"]==rpc_id
    return obj
def main():
    assert request("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"osf-regression-healthcheck","version":"1"}},"init")["result"]["protocolVersion"]=="2025-11-25"
    tools=request("tools/list",{},"list")["result"]["tools"]
    schema=next(x["inputSchema"] for x in tools if x["name"]=="osf_search")
    assert set(schema["required"])=={"kind","query"} and schema["properties"]["limit"]["type"]=="integer"
    print("PASS initialize and discovered real search schema",flush=True)
    for message,reason in [({"query":"coastal"},"missing_kind"),({"kind":"registration","query":"coastal","limit":"1"},"invalid_limit")]:
        body=request("tools/call",{"name":"osf_search","arguments":message},reason)
        assert body["error"]["code"]==-32602 and body["error"]["data"]["reason"]==reason and "result" not in body
        print("PASS corrected diagnostic:",reason,body["error"]["code"],flush=True)
    body=request("tools/call",{"name":"osf_search","arguments":{"kind":"registration","query":"coastal","limit":1}},"valid")
    assert "error" not in body and body["result"]["isError"] is False
    assert isinstance(body["result"]["structuredContent"],dict)
    print("PASS corrected live public OSF search",flush=True)
if __name__=="__main__":main()
