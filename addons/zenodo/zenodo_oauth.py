"""Confidential-client Zenodo sandbox OAuth test; token stays in process memory."""
import argparse, getpass, json, os, secrets, hmac, time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from zenodo import NoRedirect, AdapterError, MAX_BYTES
from sandbox_deposit import run, BASE

CALLBACK="http://127.0.0.1:8765/callback"
SCOPE="deposit:write deposit:actions"
AUTHORIZE=BASE+"/oauth/authorize"
TOKEN=BASE+"/oauth/token"

def authorization_url(client_id,state):
    return AUTHORIZE+"?"+urlencode({"client_id":client_id,"response_type":"code","redirect_uri":CALLBACK,
        "scope":SCOPE,"state":state})

def parse_callback(path,state):
    p=urlsplit(path)
    q=parse_qs(p.query,keep_blank_values=True)
    if p.path!="/callback" or p.netloc or len(q.get("state",[]))!=1 or not hmac.compare_digest(q["state"][0],state):
        raise AdapterError("OAuth callback rejected")
    if "error" in q or len(q.get("code",[]))!=1 or not q["code"][0]:
        raise AdapterError("OAuth authorization declined or invalid")
    return q["code"][0]

def token_request(client_id, client_secret, code):
    data=urlencode({"grant_type":"authorization_code","client_id":client_id,"client_secret":client_secret,
                    "code":code,"redirect_uri":CALLBACK}).encode()
    req=Request(TOKEN,data=data,method="POST",headers={"Content-Type":"application/x-www-form-urlencoded","Accept":"application/json"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=20) as r: raw=r.read(MAX_BYTES+1)
    except (HTTPError,URLError,OSError,TimeoutError):
        raise AdapterError("Sandbox OAuth token exchange failed; no automatic retry") from None
    if len(raw)>MAX_BYTES: raise AdapterError("Invalid OAuth response")
    try: result=json.loads(raw)
    except (ValueError,UnicodeError): raise AdapterError("Invalid OAuth response") from None
    return access_token(result)

def access_token(result):
    if not isinstance(result,dict) or str(result.get("token_type","")).lower()!="bearer" or not isinstance(result.get("access_token"),str) or not result["access_token"]:
        raise AdapterError("Invalid OAuth token response")
    if "scope" in result and not set(SCOPE.split()).issubset(set(str(result["scope"]).split())):
        raise AdapterError("Required sandbox deposit scopes were not granted")
    return result["access_token"]

def await_callback(client_id):
    state=secrets.token_urlsafe(32); output={}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            try: output["code"]=parse_callback(self.path,state)
            except AdapterError:
                self.send_response(400); self.end_headers(); self.wfile.write(b"Invalid callback. Return to your terminal."); return
            self.send_response(200); self.send_header("Cache-Control","no-store"); self.send_header("Referrer-Policy","no-referrer")
            self.end_headers(); self.wfile.write(b"Sandbox OAuth authorized. Return to your terminal.")
    with HTTPServer(("127.0.0.1",8765),Handler) as server:
        server.timeout=1
        print("Open this authorization URL in your normal browser on this computer:\n"+authorization_url(client_id,state),flush=True)
        end=time.monotonic()+300
        while "code" not in output and time.monotonic()<end: server.handle_request()
    if "code" not in output: raise AdapterError("Authorization timed out")
    return output["code"]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-sandbox-test",action="store_true")
    parser.add_argument("--resume")
    parser.add_argument("--receipt",default="zenodo-sandbox-receipt.json")
    a=parser.parse_args(); path=Path(a.receipt)
    if path.exists() and not a.resume: parser.error("Receipt exists; reconcile before creating another deposit.")
    client_id=os.getenv("ZENODO_SANDBOX_CLIENT_ID") or input("Registered sandbox OAuth client ID: ").strip()
    secret=os.getenv("ZENODO_SANDBOX_CLIENT_SECRET") or getpass.getpass("Sandbox OAuth client secret (hidden): ")
    if not client_id or not secret: parser.error("Registered sandbox OAuth client credentials required.")
    def save(obj):
        tmp=path.with_name(path.name+".tmp")
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as f: json.dump(obj,f,indent=2)
        os.replace(tmp,path)
    try:
        token=token_request(client_id,secret,await_callback(client_id))
        print(json.dumps(run(token,save,resume=a.resume,publish=a.publish_sandbox_test),indent=2))
    except (AdapterError,OSError) as e:
        parser.exit(1,str(e)+"\nReconcile receipt before any retry.\n")

if __name__=="__main__": main()
