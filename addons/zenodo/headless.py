"""Headless sandbox acceptance: explicit token, no browser, no credential prompts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from zenodo import AdapterError, NoRedirect
from sandbox_deposit import BASE, DEPOSIT, FILENAME, TITLE, paper, request_json, run, verify_record

REFERENCE = "666706"
AUTOMATED_TITLE = TITLE + " - Automated API Acceptance"

class PublicDownloadRedirect(HTTPRedirectHandler):
    """Allow only anonymous HTTPS requests to the observed CERN sandbox host."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        if u.scheme != "https" or u.netloc != "zenodo-download-test.cern.ch" or req.has_header("Authorization"):
            raise AdapterError("Unexpected sandbox public-file redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def public_verify(record_id, title=TITLE):
    if not str(record_id).isascii() or not str(record_id).isdigit():
        raise AdapterError("Invalid sandbox record identifier")
    record_id = str(record_id)
    data = paper()
    record = request_json("GET", BASE + "/api/records/" + record_id, None)
    verify_record(record, record_id, data, title)
    doi = record.get("doi") or record.get("metadata", {}).get("doi", "")
    if not isinstance(doi, str) or not doi.startswith("10.5072/"):
        raise AdapterError("Missing sandbox test DOI")
    url = BASE + "/records/" + record_id + "/files/" + FILENAME + "?download=1"
    try:
        with build_opener(PublicDownloadRedirect()).open(Request(url, headers={"User-Agent":"OSF-Open-Headless/0.1"}), timeout=20) as response:
            downloaded = response.read(len(data)+1)
    except (HTTPError, URLError, OSError, TimeoutError):
        raise AdapterError("Anonymous file download failed") from None
    if downloaded != data:
        raise AdapterError("Anonymous file bytes differ from fixture")
    return {"id":record_id,"doi":doi,"url":BASE+"/records/"+record_id,
            "bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
            "state":"public_file_verified"}

def required_token():
    token = os.environ.get("ZENODO_SANDBOX_TOKEN")
    if not token:
        raise AdapterError("ZENODO_SANDBOX_TOKEN is missing; configure a sandbox-only scoped token securely. No browser or write attempted.")
    return token

def check_auth(token):
    record = request_json("GET", DEPOSIT+"/"+REFERENCE, token)
    verify_record(record, REFERENCE, paper())
    return {"state":"authenticated_reference_read_verified","id":REFERENCE}

def execute_publish(path, resume=False):
    token = required_token()
    check_auth(token)
    # Exclusive lock prevents concurrent create or resume against the same receipt.
    lock = path.with_name(path.name+".lock")
    fd = os.open(lock, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    os.close(fd)
    try:
        if resume:
            previous = json.loads(path.read_text())
            ident = previous.get("id")
            if not isinstance(ident,str) or not ident.isascii() or not ident.isdigit() or ident == REFERENCE:
                raise AdapterError("Cannot safely reconcile this receipt; no new record created")
        else:
            ident = None
            fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w") as f:
                json.dump({"state":"reserved","title":AUTOMATED_TITLE},f)
        def save(obj):
            tmp=path.with_name(path.name+".tmp")
            fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w") as f: json.dump(obj,f,indent=2)
            os.replace(tmp,path)
        result = run(token,save,resume=ident,publish=True,title=AUTOMATED_TITLE)
        verified = public_verify(result["id"],AUTOMATED_TITLE)
        save(verified)
        return verified
    finally:
        lock.unlink()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["verify-reference","check-auth","publish","resume"])
    p.add_argument("--receipt", default="zenodo-automated-api-receipt.json")
    a=p.parse_args()
    try:
        if a.action=="verify-reference": result=public_verify(REFERENCE)
        elif a.action=="check-auth": result=check_auth(required_token())
        else: result=execute_publish(Path(a.receipt),resume=a.action=="resume")
        print(json.dumps(result,indent=2))
    except (AdapterError,OSError,ValueError) as e:
        p.exit(1,str(e)+"\nReconcile any existing receipt before retrying.\n")

if __name__=="__main__": main()
