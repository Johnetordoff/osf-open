"""Independent, anonymous, read-only Zenodo public metadata adapter."""
import argparse
import json
import re
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

BASE = "https://zenodo.org/api/records"
MAX_BYTES = 4 * 1024 * 1024

class AdapterError(Exception):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request_json(url):
    req = Request(url, headers={"Accept": "application/json",
        "User-Agent": "OSF-Open-Addons/0.1 (+https://github.com/Johnetordoff/osf-open)"}, method="GET")
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            raw = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        retry = exc.headers.get("Retry-After") if exc.code == 429 else None
        raise AdapterError(f"Zenodo HTTP {exc.code}" + (f"; Retry-After: {retry}" if retry else "")) from None
    except (URLError, TimeoutError, OSError, HTTPException):
        raise AdapterError("Zenodo connection unavailable") from None
    if len(raw) > MAX_BYTES:
        raise AdapterError("Response too large")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise AdapterError("Invalid JSON response") from None

def normalize(record):
    if not isinstance(record, dict) or not re.fullmatch(r"[0-9]{1,20}", str(record.get("id", ""))):
        raise AdapterError("Invalid record ID")
    rid = str(record["id"])
    meta = record.get("metadata")
    if not isinstance(meta, dict):
        raise AdapterError("Missing record metadata")
    title = meta.get("title")
    if not isinstance(title, str) or not title.strip():
        raise AdapterError("Missing record title")
    dois = [d for d in (meta.get("doi"), record.get("doi")) if d is not None]
    if (any(not isinstance(d, str) or not d.strip() for d in dois)
            or len({d.casefold() for d in dois}) > 1):
        raise AdapterError("Invalid or conflicting record DOI")
    creators = meta.get("creators", [])
    if not isinstance(creators, list):
        raise AdapterError("Invalid creators")
    return {"provider": "zenodo", "id": rid, "source": f"https://zenodo.org/records/{rid}",
        "title": title, "doi": dois[0] if dois else None,
        "publication_date": meta.get("publication_date"),
        "creators": [c["name"] for c in creators if isinstance(c, dict) and isinstance(c.get("name"), str)]}

def search(query, page=1, size=10, transport=request_json):
    if not isinstance(query, str) or not query.strip() or len(query) > 300:
        raise ValueError("Provide a nonempty public query, at most 300 characters")
    if type(page) is not int or type(size) is not int or not 1 <= page <= 100 or not 1 <= size <= 25:
        raise ValueError("Invalid page or size")
    data = transport(BASE + "?" + urlencode({"q": query, "page": page, "size": size}))
    hits = data.get("hits") if isinstance(data, dict) else None
    if not isinstance(hits, dict) or not isinstance(hits.get("hits"), list) or len(hits["hits"]) > size:
        raise AdapterError("Unexpected search response")
    total = hits.get("total")
    if isinstance(total, dict):
        total = total.get("value")
    return {"provider": "zenodo", "page": page, "size": size, "total": total,
            "records": [normalize(r) for r in hits["hits"]]}

def fetch(identifier, transport=request_json):
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9]{1,20}", identifier):
        raise ValueError("Use a numeric Zenodo record ID")
    result = normalize(transport(BASE + "/" + identifier))
    if result["id"] != identifier:
        raise AdapterError("Returned record ID differs")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--size", type=int, default=10)
    f = sub.add_parser("fetch")
    f.add_argument("identifier")
    a = parser.parse_args()
    try:
        result = search(a.query, a.page, a.size) if a.command == "search" else fetch(a.identifier)
    except (ValueError, AdapterError) as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
