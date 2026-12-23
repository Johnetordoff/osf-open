"""Independent, anonymous OpenAIRE Graph public research-product adapter."""
import argparse
import json
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://api.openaire.eu/graph/v3/research-products"
SOURCE = "OpenAIRE Graph"
LICENSE = "CC BY (OpenAIRE Graph metadata; source material may differ)"
MAX_BYTES = 4 * 1024 * 1024
ID = re.compile(r"[a-zA-Z0-9_]{1,64}::[a-zA-Z0-9._-]{1,128}\Z")
UA = "OSF-Open-Addons/0.1 (+https://github.com/Johnetordoff/osf-open)"


class AdapterError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request_json(url):
    if not (url == BASE or url.startswith(BASE + "?") or url.startswith(BASE + "/")):
        raise ValueError("Only the fixed OpenAIRE Graph endpoint is allowed")
    req = Request(url, headers={"Accept": "application/json", "User-Agent": UA}, method="GET")
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            if response.status != 200:
                raise AdapterError(f"OpenAIRE HTTP {response.status}")
            raw = response.read(MAX_BYTES + 1)
    except HTTPError as error:
        retry = error.headers.get("Retry-After") if error.code == 429 else None
        raise AdapterError(f"OpenAIRE HTTP {error.code}" + ("; respect Retry-After" if retry else "")) from None
    except (URLError, TimeoutError, OSError, HTTPException):
        raise AdapterError("OpenAIRE connection unavailable") from None
    if len(raw) > MAX_BYTES:
        raise AdapterError("Response too large")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise AdapterError("Invalid OpenAIRE JSON") from None


def record_url(identifier):
    if not isinstance(identifier, str) or not ID.fullmatch(identifier):
        raise ValueError("Use a valid OpenAIRE research-product ID")
    return BASE + "/" + quote(identifier, safe=":")


def normalize(record):
    if not isinstance(record, dict):
        raise AdapterError("Invalid record")
    identifier = record.get("id")
    title = record.get("mainTitle")
    if not isinstance(identifier, str) or not ID.fullmatch(identifier):
        raise AdapterError("Invalid OpenAIRE ID")
    if not isinstance(title, str) or not title.strip():
        raise AdapterError("Missing research-product title")
    pids = record.get("pids")
    if pids is None:
        pids = []
    if not isinstance(pids, list):
        raise AdapterError("Malformed PID list")
    dois = []
    for item in pids:
        if not isinstance(item, dict) or item.get("scheme") != "doi":
            continue
        value = item.get("value")
        if isinstance(value, str) and len(value) <= 512 and re.fullmatch(r"10\.\d{4,9}/[^\s]+", value):
            if value not in dois:
                dois.append(value)
    authors = record.get("authors")
    if authors is None:
        authors = []
    if not isinstance(authors, list):
        raise AdapterError("Malformed author list")
    return {"provider": SOURCE, "metadata_license": LICENSE, "id": identifier,
            "source": record_url(identifier), "title": title, "dois": dois,
            "doi_links": ["https://doi.org/" + quote(d, safe="/") for d in dois],
            "publication_date": record.get("publicationDate"),
            "type": record.get("type"),
            "authors": [a["fullName"] for a in authors if isinstance(a, dict)
                        and isinstance(a.get("fullName"), str)]}


def search(query, page=1, size=5, transport=request_json):
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError("Provide a nonempty public query of at most 200 characters")
    if type(page) is not int or type(size) is not int or not 1 <= page <= 100 or not 1 <= size <= 10:
        raise ValueError("Invalid page or size")
    data = transport(BASE + "?" + urlencode({"search": query, "page": page, "pageSize": size}))
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise AdapterError("Unexpected OpenAIRE search response")
    if len(data["results"]) > size:
        raise AdapterError("Returned page exceeds requested bound")
    header = data.get("header")
    if not isinstance(header, dict):
        raise AdapterError("Missing search response header")
    total = header.get("numFound")
    if type(total) is not int or total < 0:
        raise AdapterError("Invalid result count")
    return {"provider": SOURCE, "metadata_license": LICENSE, "page": page,
            "size": size, "total": total, "records": [normalize(r) for r in data["results"]]}


def fetch(identifier, transport=request_json):
    result = normalize(transport(record_url(identifier)))
    if result["id"] != identifier:
        raise AdapterError("Returned record ID differs")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--size", type=int, default=5)
    f = sub.add_parser("fetch")
    f.add_argument("identifier")
    args = parser.parse_args()
    try:
        result = search(args.query, args.page, args.size) if args.command == "search" else fetch(args.identifier)
    except (ValueError, AdapterError) as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
