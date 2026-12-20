"""Read-only synthetic health-check against measured routes; native plugin separately tested as owner QA."""
from pathlib import Path
from runpy import run_path

# Resolve the sibling explicitly so the probes work under python -I.
call = run_path(str(Path(__file__).with_name("probe_transport.py")))["call"]


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization so regression checks are enabled.")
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
