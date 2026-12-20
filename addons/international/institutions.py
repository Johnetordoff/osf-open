"""Policy-bounded Asian university public research metadata profiles.

Tokyo/Kyoto: OpenAlex repository-index metadata, never direct harvesting.
PKU: published dataset metadata via the institutional Dataverse API.
No write requests, content downloads, private access, bulk harvesting or cache.
"""
import argparse
from http.client import HTTPException
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

UA = "OSF-Open-Addons/0.1 (+https://github.com/Johnetordoff/osf-open)"
MAX_BYTES = 2 * 1024 * 1024
MAX_QUERY = 120
MAX_RESULTS = 3
OA = "https://api.openalex.org/works"
PKU = "https://opendata.pku.edu.cn/api/search"
PKU_FETCH = "https://opendata.pku.edu.cn/api/datasets/:persistentId/"
DOI = re.compile(r"10\.18170/[A-Za-z0-9._/-]{1,100}\Z", re.I)
WORK = re.compile(r"W[0-9]{1,20}\Z")
PROFILES = {
    "utokyo": {
        "institution": "University of Tokyo",
        "source_id": "S4306402154",
        "repository": "https://repository.dl.itc.u-tokyo.ac.jp/",
        "policy": "https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/45073071395097-Are-there-any-restrictions-on-the-use-of-items",
        "allowed_landing_hosts": ["repository.dl.itc.u-tokyo.ac.jp", "hdl.handle.net", "doi.org"],
        "deposit": "https://support.dl.itc.u-tokyo.ac.jp/hc/en-us/articles/56721936186265-Deposit-Research-Data-via-UTokyo-Repository-Self-Archive",
        "write_requires": ["Current eligible UTokyo affiliates or eligible work from prior affiliation; Self Archive requires a UTokyo Account and registration",
                           "Clear copyright, co-author and publisher rights and embargoes",
                           "Obtain institutional permission for automated write access and a disposable test environment"],
    },
    "kyoto": {
        "institution": "Kyoto University",
        "source_id": "S4306401454",
        "repository": "https://repository.kulib.kyoto-u.ac.jp/",
        "policy": "https://www.kulib.kyoto-u.ac.jp/uploads/oa_KURENAI-policy_en.pdf",
        "allowed_landing_hosts": ["repository.kulib.kyoto-u.ac.jp", "hdl.handle.net", "doi.org"],
        "deposit": "https://www.kulib.kyoto-u.ac.jp/openaccess/1404333?lang=en",
        "write_requires": ["Eligible Kyoto affiliates, participating groups, or committee-approved authors",
                           "Required registration/approval and clearance of publisher and other rights",
                           "Institution-approved automated submission method and disposable test environment"],
    },
    "pku": {
        "institution": "Peking University",
        "repository": "https://opendata.pku.edu.cn/",
        "policy": "https://opendata.pku.edu.cn/handbook.xhtml",
        "deposit": "https://opendata.pku.edu.cn/",
        "write_requires": ["PKU handbook describes campus-authenticated users only for creation/publishing during beta; verify current rule and approved role",
                           "Review platform and collection terms, privacy, consent, restrictions and curation",
                           "Obtain PKU-approved API/write path, scoped credentials and disposable test environment"],
    },
}


class AdapterError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def get(url):
    # Fixed, GET-only published metadata URLs. No arbitrary URL or redirect.
    root, _, query = url.partition("?")
    if not (root in (PKU, PKU_FETCH, OA) or
            (root.startswith(OA + "/") and WORK.fullmatch(root[len(OA) + 1:]))):
        raise ValueError("Unknown public metadata endpoint")
    req = Request(url, headers={"Accept": "application/json", "User-Agent": UA}, method="GET")
    try:
        with build_opener(NoRedirect()).open(req, timeout=20 if root == PKU_FETCH else 12) as response:
            if response.status != 200:
                raise AdapterError(f"Provider HTTP {response.status}")
            data = response.read(MAX_BYTES + 1)
    except HTTPError as e:
        raise AdapterError(f"Provider HTTP {e.code}; stop, do not retry or bypass") from None
    except (URLError, OSError, HTTPException) as error:
        if isinstance(getattr(error, "reason", error), TimeoutError):
            raise AdapterError("Provider timed out; no retries") from None
        raise AdapterError("Provider unavailable; no retries") from None
    if len(data) > MAX_BYTES:
        raise AdapterError("Metadata response too large")
    try:
        value = json.loads(data)
    except (ValueError, UnicodeError):
        raise AdapterError("Not JSON; stop rather than bypass a possible access challenge") from None
    if not isinstance(value, dict):
        raise AdapterError("Unexpected provider response")
    return value


def profile(provider):
    if provider not in PROFILES:
        raise ValueError("Unknown institution profile")
    return PROFILES[provider]


def bounds(query, size):
    if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY:
        raise ValueError("Supply a short public research query")
    if type(size) is not int or not 1 <= size <= MAX_RESULTS:
        raise ValueError("At most three results, no pagination")


def catalog_doi(value):
    if not isinstance(value, str):
        raise ValueError("Use a PKU DOI")
    if value.lower().startswith("doi:"):
        value = value[4:]
    if not DOI.fullmatch(value) or any(part in ("", ".", "..") for part in value.split("/")[1:]):
        raise ValueError("Use a PKU DOI (10.18170/...)")
    return "doi:" + value


def safe_doi_link(value):
    return "https://doi.org/" + quote(value.removeprefix("doi:"), safe="/")


def pku_search(query, size, transport):
    data = transport(PKU + "?" + urlencode({"q": query, "type": "dataset", "per_page": size}))
    if data.get("status") != "OK" or not isinstance(data.get("data"), dict):
        raise AdapterError("PKU search failed or unavailable")
    items = data["data"].get("items")
    if not isinstance(items, list) or len(items) > size:
        raise AdapterError("Invalid result list")
    results = []
    for item in items:
        if (not isinstance(item, dict) or item.get("type") != "dataset"
                or not isinstance(item.get("published_at"), str) or not item["published_at"].strip()):
            raise AdapterError("Result not a confirmed published dataset")
        try:
            identifier = catalog_doi(item.get("global_id"))
        except ValueError:
            raise AdapterError("Invalid published dataset DOI") from None
        title = item.get("name")
        if not isinstance(title, str) or not title.strip():
            raise AdapterError("Missing dataset title")
        results.append({"institution": PROFILES["pku"]["institution"], "mode": "direct PKU Dataverse public metadata",
                        "id": identifier, "title": title, "source": safe_doi_link(identifier),
                        "published_at": item["published_at"], "reuse": "Check dataset-specific terms; no file access"})
    return results


def pku_fetch(identifier, transport):
    identifier = catalog_doi(identifier)
    data = transport(PKU_FETCH + "?" + urlencode({"persistentId": identifier}))
    if data.get("status") != "OK" or not isinstance(data.get("data"), dict):
        raise AdapterError("PKU published version unavailable")
    dataset = data["data"]
    version = dataset.get("latestVersion")
    # Anonymous requests only; older PKU Dataverse exposes DOI components on the dataset.
    if not isinstance(version, dict) or version.get("versionState") != "RELEASED":
        raise AdapterError("No confirmed released version")
    major, minor = version.get("versionNumber"), version.get("versionMinorNumber")
    if not (re.fullmatch(r"[1-9][0-9]*", str(major)) and re.fullmatch(r"0|[1-9][0-9]*", str(minor))):
        raise AdapterError("Missing or invalid release number")
    parts = [dataset.get("protocol"), dataset.get("authority"), dataset.get("identifier")]
    if not all(isinstance(part, str) for part in parts) or parts[0].lower() != "doi":
        raise AdapterError("Published DOI components not present")
    returned = "doi:" + parts[1] + "/" + parts[2]
    if catalog_doi(returned).lower() != identifier.lower():
        raise AdapterError("Published DOI mismatch")
    # Older Dataverse versions omit this field. A supplied release ID must agree.
    nested = version.get("datasetPersistentId", identifier)
    if not isinstance(nested, str) or nested.lower() != identifier.lower():
        raise AdapterError("Release DOI mismatch")
    blocks = version.get("metadataBlocks")
    citation = blocks.get("citation") if isinstance(blocks, dict) else None
    fields = citation.get("fields") if isinstance(citation, dict) else None
    if not isinstance(fields, list):
        raise AdapterError("Missing public citation metadata")
    titles = [f.get("value") for f in fields if isinstance(f, dict) and f.get("typeName") == "title"]
    if len(titles) != 1 or not isinstance(titles[0], str) or not titles[0].strip():
        raise AdapterError("Missing or ambiguous title")
    title = titles[0]
    terms = version.get("termsOfUse")
    license_value = version.get("license")
    lic = license_value if isinstance(license_value, str) else (
        license_value.get("name") if isinstance(license_value, dict) else None)
    return {"institution": PROFILES["pku"]["institution"], "mode": "direct PKU Dataverse public metadata",
            "id": identifier, "title": title, "source": safe_doi_link(identifier),
            "version": f"{major}.{minor}",
            "license": lic, "terms_present": bool(terms),
            "reuse": "Review original dataset terms and restrictions; no file access"}


def landing_url(value, hosts):
    if not isinstance(value, str) or len(value) > 1024:
        return None
    # urlsplit may silently discard tabs/newlines or raise on malformed hosts.
    # In either case the location is not evidence. Keep checking other locations.
    if any(ord(ch) < 32 or ord(ch) == 127 or ch.isspace() for ch in value):
        return None
    try:
        u = urlsplit(value)
        path = unquote(u.path)
    except ValueError:
        return None
    if (any(ord(ch) < 32 or ord(ch) == 127 for ch in path)
            or "\\" in path or any(part in (".", "..") for part in path.split("/"))):
        return None
    # The canonical resolver accepts HTTPS for a legacy HTTP handle link.
    # Only normalize a plain, recognized Handle identifier on its exact host;
    # never upgrade or follow arbitrary university, signed or third-party URLs.
    if (u.scheme == "http" and u.netloc == "hdl.handle.net" and
            "hdl.handle.net" in hosts and not u.query and not u.fragment and
            re.fullmatch(r"/[0-9]+(?:\.[0-9]+)*/[A-Za-z0-9._/-]+", u.path)):
        u = u._replace(scheme="https")
    if u.scheme != "https" or u.netloc not in hosts or u.username or u.password:
        return None
    if u.query or u.fragment:
        return None  # never expose possible signed URLs
    return u.geturl()


def indexed_record(provider, rec):
    p = profile(provider)
    if not isinstance(rec, dict):
        raise AdapterError("Invalid indexed work")
    rid = rec.get("id")
    prefix = "https://openalex.org/"
    if not isinstance(rid, str) or not rid.startswith(prefix) or not WORK.fullmatch(rid[len(prefix):]):
        raise AdapterError("Invalid OpenAlex work ID")
    title = rec.get("display_name")
    if not isinstance(title, str) or not title.strip():
        raise AdapterError("Missing indexed title")
    locations = rec.get("locations")
    if not isinstance(locations, list):
        raise AdapterError("No repository provenance")
    matches = []
    for loc in locations:
        if not isinstance(loc, dict) or not isinstance(loc.get("source"), dict):
            continue
        if loc["source"].get("id") != "https://openalex.org/" + p["source_id"]:
            continue
        url = landing_url(loc.get("landing_page_url"), p["allowed_landing_hosts"])
        if url:
            matches.append({"repository_link": url, "license": loc.get("license"), "version": loc.get("version")})
    if not matches:
        raise AdapterError("No verified institution repository location")
    return {"institution": p["institution"], "mode": "indirect OpenAlex repository index",
            "metadata_license": "OpenAlex CC0; source content terms remain",
            "source_id": p["source_id"], "id": rid[len(prefix):], "title": title,
            "source": rid, "repository_locations": matches,
            "publication_year": rec.get("publication_year"),
            "reuse": "No full text, files, or direct university harvesting"}


def indexed_search(provider, query, size, transport):
    p = profile(provider)
    params = {"filter": "locations.source.id:" + p["source_id"], "search": query,
              "per_page": size, "select": "id,display_name,publication_year,locations"}
    data = transport(OA + "?" + urlencode(params))
    results = data.get("results")
    if not isinstance(results, list) or len(results) > size:
        raise AdapterError("Invalid OpenAlex search response")
    return [indexed_record(provider, r) for r in results]


def indexed_fetch(provider, identifier, transport):
    if not isinstance(identifier, str) or not WORK.fullmatch(identifier):
        raise ValueError("Use an OpenAlex work ID")
    result = indexed_record(provider, transport(OA + "/" + identifier + "?" + urlencode(
        {"select": "id,display_name,publication_year,locations"})))
    if result["id"] != identifier:
        raise AdapterError("Work ID mismatch")
    return result


def search(provider, query, size=1, transport=get):
    profile(provider)
    bounds(query, size)
    return pku_search(query, size, transport) if provider == "pku" else indexed_search(provider, query, size, transport)


def fetch(provider, identifier, transport=get):
    profile(provider)
    return pku_fetch(identifier, transport) if provider == "pku" else indexed_fetch(provider, identifier, transport)


def write_status(provider):
    p = profile(provider)
    return {"institution": p["institution"], "status": "disabled", "remote_write": False,
            "official_submission": p["deposit"], "policy": p["policy"],
            "requirements": p["write_requires"] + ["Explicit owner-approved real action, exact target, rights and consent review",
                                                   "Sandbox-only trial and independent verified receipt"],
            "reason": "Institution-specific automated write authorization and test target unverified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=sorted(PROFILES))
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--size", type=int, default=1)
    f = sub.add_parser("fetch")
    f.add_argument("identifier")
    sub.add_parser("write-status")
    a = parser.parse_args()
    try:
        if a.command == "search":
            result = search(a.provider, a.query, a.size)
        elif a.command == "fetch":
            result = fetch(a.provider, a.identifier)
        else:
            result = write_status(a.provider)
    except (ValueError, AdapterError) as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
