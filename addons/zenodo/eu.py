"""Public read-only Zenodo EU Open Research Repository community adapter."""
import argparse
import json
import re
from urllib.parse import urlencode
from zenodo import BASE, AdapterError, normalize, request_json

COMMUNITY = "eu"
SOURCE = "https://zenodo.org/communities/eu/"
POLICY = "https://zenodo.org/communities/eu/curation-policy"


def normalize_eu(record):
    result = normalize(record)
    communities = record["metadata"].get("communities")
    if not isinstance(communities, list) or not any(
        isinstance(c, dict) and c.get("id") == COMMUNITY for c in communities
    ):
        raise AdapterError("Record's membership in the EU community is not verified")
    return {**result, "community": COMMUNITY, "community_source": SOURCE, "curation_policy": POLICY}


def search(query="", page=1, size=5, transport=request_json):
    if not isinstance(query, str) or len(query) > 300:
        raise ValueError("Provide a public query, at most 300 characters")
    if type(page) is not int or type(size) is not int or not 1 <= page <= 100 or not 1 <= size <= 10:
        raise ValueError("Invalid page or size")
    params = {"communities": COMMUNITY, "page": page, "size": size}
    if query.strip():
        params["q"] = query
    payload = transport(BASE + "?" + urlencode(params))
    hits = payload.get("hits") if isinstance(payload, dict) else None
    if not isinstance(hits, dict) or not isinstance(hits.get("hits"), list) or len(hits["hits"]) > size:
        raise AdapterError("Unexpected community search response")
    total = hits.get("total")
    if isinstance(total, dict):
        total = total.get("value")
    return {"provider": "zenodo", "community": COMMUNITY, "community_source": SOURCE,
            "total": total, "page": page, "size": size,
            "records": [normalize_eu(r) for r in hits["hits"]]}


def fetch(identifier, transport=request_json):
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9]{1,20}", identifier):
        raise ValueError("Use a numeric Zenodo record ID")
    result = normalize_eu(transport(BASE + "/" + identifier))
    if result["id"] != identifier:
        raise AdapterError("Returned record ID differs")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("query", nargs="?", default="")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--size", type=int, default=5)
    f = sub.add_parser("fetch")
    f.add_argument("identifier")
    a = p.parse_args()
    try:
        result = search(a.query, a.page, a.size) if a.command == "search" else fetch(a.identifier)
    except (ValueError, AdapterError) as error:
        p.exit(1, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
