"""Read-only synthetic health-check against measured routes; native plugin separately tested as owner QA."""
import json
import subprocess
BASE = "https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/"
def call(client,method,params,ident):
    p=subprocess.run(["curl","-fsS","--max-time","25","-A","OSF-regression-healthcheck/1.0","-H","Content-Type: application/json","-H","Accept: application/json, text/event-stream","--data-binary",json.dumps({"jsonrpc":"2.0","id":ident,"method":method,"params":params}),BASE+client],check=True,capture_output=True,text=True)
    value=json.loads(p.stdout)
    assert value["jsonrpc"]=="2.0" and value["id"]==ident
    return value
def main():
    err=call("codex","tools/call",{"name":"osf_regression_unknown","arguments":{}},"unknown")
    assert err["error"]["code"]==-32602 and err["error"]["data"]["reason"]=="unknown_tool"
    assert "tools/list" in err["error"]["message"]
    listing=call("codex","tools/list",{},"discover")
    assert any(x["name"]=="osf_fetch" for x in listing["result"]["tools"])
    good=call("codex","tools/call",{"name":"osf_fetch","arguments":{"kind":"registration","identifier":"h79ws"}},"recover")
    assert good["result"]["isError"] is False and good["result"]["structuredContent"]["id"]=="h79ws"
    print("PASS Codex unknown tool, discovery, and public retrieval")
    bad=call("chatgpt-live","tools/call",{"name":"osf_fetch","arguments":{"kind":"registration","identifier":"bad/private/path"}},"invalid")
    assert bad["result"]["isError"] is True and bad["result"]["_meta"]["diagnosticReason"]=="invalid_identifier"
    good=call("chatgpt-live","tools/call",{"name":"osf_fetch","arguments":{"kind":"registration","identifier":"h79ws"}},"corrected")
    assert good["result"]["isError"] is False and good["result"]["structuredContent"]["id"]=="h79ws"
    print("PASS measured ChatGPT Live route invalid identifier and public retrieval")
if __name__=="__main__":main()
