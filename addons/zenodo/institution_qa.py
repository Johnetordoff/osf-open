"""One public, read-only institutional fixture per invocation.

Use --live --provider NAME only in an eligible QA window. No login, file
requests, redirects, searches across institutions, retries or response logs.
"""
import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError, URLError

# -I excludes the script directory; use only the exact source beside this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import institutions
import invenio_read
from zenodo import AdapterError
sys.path.pop(0)

UVA_DOI = "10.18130/V3/LLI15D"
CASES = {
    "uva": "provider-uva-citation",
    "vcu": "provider-vcu-identify",
    "nyu": "provider-invenio-nyu",
    "zenodo-sandbox": "provider-invenio-sandbox",
}
RECORDS = {
    "nyu": ("ultraviolet", "8kwtw-sfc84", "10.58153/8kwtw-sfc84"),
    "zenodo-sandbox": ("zenodo-sandbox", "664615", "10.5072/zenodo.664615"),
}


def now():
    return datetime.now(timezone.utc)


def retry_not_before(header, clock):
    """Parse only the standard HTTP delay or date; never echo the header."""
    if not isinstance(header, str) or len(header) > 80:
        return None
    try:
        if header.isascii() and header.isdecimal():
            deadline = clock + timedelta(seconds=int(header))
        else:
            deadline = parsedate_to_datetime(header)
            if deadline.tzinfo is None:
                return None
            deadline = deadline.astimezone(timezone.utc)
        return max(deadline, clock).isoformat()
    except (TypeError, ValueError, OverflowError):
        return None


def probe(name):
    if name == "uva":
        rows = institutions.uva_search(UVA_DOI, size=1)
        if len(rows) != 1:
            return False
        row = rows[0]
        return (row["provider"] == "uva-libradata"
                and row["id"].casefold() == ("doi:" + UVA_DOI).casefold()
                and row["source"].casefold() == ("https://doi.org/" + UVA_DOI).casefold()
                and row["version"] == "1.0" and bool(row["title"].strip()))
    if name == "vcu":
        row = institutions.vcu_identify()
        return (row["provider"] == "vcu-scholars-compass"
                and row["base_url"] == institutions.VCU and bool(row["name"].strip()))
    provider, identifier, doi = RECORDS[name]
    row = invenio_read.fetch(provider, identifier)
    return (row["provider"] == provider and row["id"] == identifier
            and row["doi"] == doi and bool(row["title"].strip())
            and row["source"] == invenio_read.base(provider).replace("/api/records", "/records") + "/" + identifier)


def outcome(name, clock=now):
    result = {"integration": CASES[name], "phase": "adapter", "http_status": 0, "reason": "unverified"}
    try:
        result.update(http_status=200, reason="pass" if probe(name) else "content")
    except Exception as error:
        context = error if isinstance(error, HTTPError) else error.__context__
        if isinstance(context, HTTPError) and type(context.code) is int and 300 <= context.code < 600:
            result.update(http_status=context.code, reason="http")
            if context.code in (429, 503) and context.headers:
                deadline = retry_not_before(context.headers.get("Retry-After"), clock())
                if deadline:
                    result["retry_not_before"] = deadline
        elif isinstance(context, (URLError, OSError, TimeoutError)) or isinstance(error, (URLError, OSError, TimeoutError)):
            result["reason"] = "network"
        elif isinstance(error, AdapterError):
            result["reason"] = "content"
        else:
            result["reason"] = "unverified"
    result["checked_at"] = clock().isoformat()
    return result


def isolated(name):
    # Bound the whole single operation, including DNS, TLS and slow reads.
    try:
        child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", name],
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=22,
                               env={key: value for key, value in os.environ.items()
                                    if key.upper() in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
                                                       "SSL_CERT_FILE", "SSL_CERT_DIR", "PATH")})
        result = json.loads(child.stdout)
        if (child.returncode != int(result.get("reason") != "pass")
                or result.get("integration") != CASES[name]
                or result.get("phase") != "adapter"
                or set(result) - {"integration", "phase", "http_status", "reason", "checked_at", "retry_not_before"}
                or type(result.get("http_status")) is not int
                or result.get("reason") not in ("pass", "http", "network", "content", "unverified")
                or (result["reason"] == "pass" and result["http_status"] != 200)):
            raise ValueError
        return result
    except subprocess.TimeoutExpired:
        reason = "network"
    except (OSError, ValueError, TypeError, AttributeError):
        reason = "unverified"
    return {"integration": CASES[name], "phase": "adapter", "http_status": 0, "reason": reason,
            "checked_at": now().isoformat()}


def main(argv):
    if len(argv) == 2 and argv[0] == "--worker" and argv[1] in CASES:
        result = outcome(argv[1])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--live", action="store_true", required=True)
        parser.add_argument("--provider", choices=sorted(CASES), required=True)
        args = parser.parse_args(argv)
        result = isolated(args.provider)
    print(json.dumps(result, sort_keys=True))
    return int(result["reason"] != "pass")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
