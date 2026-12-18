"""Sandbox-only end-to-end synthetic test paper deposit; never targets production."""
import argparse, getpass, hashlib, json, os, re, sys
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from zenodo import NoRedirect, AdapterError, MAX_BYTES

HOST = "sandbox.zenodo.org"
BASE = "https://" + HOST
DEPOSIT = BASE + "/api/deposit/depositions"
TITLE = "OSF Open Test Project - Zenodo Sandbox Integration Test"
FILENAME = "osf-open-test-paper.pdf"
META = {"title": TITLE, "upload_type": "publication", "publication_type": "preprint",
        "description": "Synthetic software-integration test only; no research findings, participants or real data. Not a scholarly publication.",
        "creators": [{"name": "OSF Open Integration Test"}], "access_right": "open",
        "keywords": ["SANDBOX TEST", "OSF Open", "synthetic fixture"]}

def paper():
    lines = ["OSF Open Test Project", "Zenodo Sandbox Integration Test",
             "SYNTHETIC TEST ONLY - NOT RESEARCH", "",
             "Abstract: This document is a software integration fixture.",
             "Methods: Create a sandbox draft, upload this file, verify its",
             "checksum and metadata, publish, then retrieve the public record.",
             "Results: No scientific observations or claims are presented.",
             "This document tests repository interoperability only."]
    stream = ("BT /F1 13 Tf 45 750 Td 19 TL " + " T* ".join(
        "(" + x.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj"
        for x in lines) + " ET").encode("ascii")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"]
    result = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for n, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{n} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(result)
    result.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(result)

def check_url(url):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != HOST or u.query or u.fragment or not u.path.startswith("/api/"):
        raise AdapterError("Refused non-sandbox or malformed API URL")
    return url

def request_json(method, url, token, payload=None, content_type="application/json"):
    check_url(url)
    headers = {"Accept": "application/json", "User-Agent": "OSF-Open-Sandbox-Test/0.2"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if payload is not None:
        headers["Content-Type"] = content_type
    req = Request(url, data=payload, method=method, headers=headers)
    try:
        with build_opener(NoRedirect()).open(req, timeout=25) as r:
            raw = r.read(MAX_BYTES + 1)
    except HTTPError as e:
        raise AdapterError(f"Sandbox {method} HTTP {e.code}; no automatic retry") from None
    except (URLError, TimeoutError, OSError):
        raise AdapterError(f"Sandbox {method} connection failed; reconcile any uncertain write before retry") from None
    if len(raw) > MAX_BYTES:
        raise AdapterError("Response exceeds bound")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise AdapterError("Invalid JSON response") from None

def rid(record):
    value = str(record.get("id", "")) if isinstance(record, dict) else ""
    if not re.fullmatch(r"[0-9]{1,20}", value):
        raise AdapterError("Missing/invalid sandbox deposition ID")
    return value

def bucket_url(record):
    url = record.get("links", {}).get("bucket", "")
    check_url(url)
    if not re.fullmatch(r"/api/files/[A-Za-z0-9-]+/?", urlsplit(url).path):
        raise AdapterError("Unexpected bucket URL")
    return url.rstrip("/") + "/" + FILENAME

def verify_record(record, expected_id, data, title=TITLE):
    if rid(record) != expected_id or record.get("metadata", {}).get("title") != title:
        raise AdapterError("Record identity or metadata mismatch")
    files = record.get("files", [])
    if not isinstance(files, list) or len(files) != 1:
        raise AdapterError("Expected exactly one synthetic paper file")
    file = files[0]
    expected = hashlib.md5(data, usedforsecurity=False).hexdigest()
    if (file.get("filename", file.get("key", "")) != FILENAME
            or str(file.get("checksum", "")).removeprefix("md5:") != expected
            or str(file.get("filesize", file.get("size", ""))) != str(len(data))):
        raise AdapterError("File identity, size or checksum mismatch")

def run(token, checkpoint, transport=request_json, resume=None, publish=False, title=TITLE):
    if title not in (TITLE, TITLE + " - Automated API Acceptance"):
        raise AdapterError("Refusing non-test paper title")
    if not token:
        raise AdapterError("Sandbox access token required")
    data = paper()
    if resume:
        if not re.fullmatch(r"[0-9]{1,20}", resume):
            raise AdapterError("Invalid resume deposition ID")
        ident = resume
        draft = transport("GET", DEPOSIT + "/" + ident, token)
    else:
        # Checkpoint before non-idempotent create; never automatically retry.
        checkpoint({"state": "create_requested", "title": title})
        draft = transport("POST", DEPOSIT, token, json.dumps({"metadata": {**META, "title": title}}).encode())
        ident = rid(draft)
        checkpoint({"state": "draft_created", "id": ident, "title": title})
    url = DEPOSIT + "/" + ident
    if rid(draft) != ident or draft.get("metadata", {}).get("title") != title:
        raise AdapterError("Refusing unrelated draft")
    if not draft.get("submitted"):
        if not draft.get("files"):
            transport("PUT", bucket_url(draft), token, data, "application/octet-stream")
        draft = transport("GET", url, token)
        verify_record(draft, ident, data, title)
        checkpoint({"state": "draft_verified", "id": ident, "sha256": hashlib.sha256(data).hexdigest()})
        if not publish:
            return {"state": "draft_verified", "id": ident, "draft_url": BASE + "/uploads/" + ident}
        checkpoint({"state": "publish_requested", "id": ident})
        transport("POST", url + "/actions/publish", token, b"{}", "application/json")
    # Public GET without bearer token is the acceptance gate.
    public = transport("GET", BASE + "/api/records/" + ident, None)
    verify_record(public, ident, data, title)
    doi = public.get("doi") or public.get("metadata", {}).get("doi", "")
    if not isinstance(doi, str) or not doi.startswith("10.5072/"):
        raise AdapterError("Public record missing expected test DOI (10.5072)")
    receipt = {"state": "public_verified", "id": ident, "doi": doi,
               "url": BASE + "/records/" + ident, "sha256": hashlib.sha256(data).hexdigest()}
    checkpoint(receipt)
    return receipt

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--publish-sandbox-test", action="store_true")
    p.add_argument("--resume", help="Existing numeric sandbox deposition ID after manual reconciliation")
    p.add_argument("--receipt", default="zenodo-sandbox-receipt.json")
    a = p.parse_args()
    path = Path(a.receipt)
    if path.exists() and not a.resume:
        p.error("Receipt already exists; reconcile before supplying --resume; never create a duplicate")
    token = os.environ.get("ZENODO_SANDBOX_TOKEN") or getpass.getpass("Zenodo SANDBOX access token (hidden): ")
    def save(obj):
        tmp = path.with_name(path.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd,"w") as f:
            json.dump(obj, f, indent=2)
        os.replace(tmp, path)
    try:
        print(json.dumps(run(token, save, resume=a.resume, publish=a.publish_sandbox_test), indent=2))
    except AdapterError as e:
        p.exit(1, str(e) + "\nConsult the local receipt before resuming; do not create another deposit.\n")

if __name__ == "__main__":
    main()

