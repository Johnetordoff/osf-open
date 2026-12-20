"""Check fixed public metadata fixtures once. Run python3 -I -B analytics/provider_checks.py.

No credentials, searches, downloads, write calls or automatic retries. Report
only check names and fixed status labels, never records, response text or URLs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
# Import only this checkout's adapters, including the sibling used by eu.py.
sys.path[:0] = [str(ROOT), *(str(ROOT / "addons" / d) for d in
                           ("zenodo", "openaire", "international"))]
try:
    import zenodo
    import eu
    import openaire
    import institutions
    from openosf import OSF
    from openosf.exceptions import TransportError
finally:
    del sys.path[:4]

ZENODO_ID = "25233199"
GRAPH_ID = "doi_dedup___::3a71df17fdc2e73e23df21a657b9df37"
WORKS = {
    "utokyo": ("W7166127860", "S4306402154", "https://doi.org/10.82337/1000015"),
    "kyoto": ("W642510776", "S4306401454", "https://hdl.handle.net/2433/282298"),
}


def check(operation, *args):
    """Keep checking independent providers. Never print an exception or response."""
    try:
        return "passed" if operation(*args) else "failed_metadata"
    except Exception as error:
        return failure(error)


def failure(error):
    if isinstance(error, (OSError, TransportError, subprocess.TimeoutExpired)):
        return "unavailable"
    message = str(error)
    match = re.search(r"\bHTTP ([345]\d\d)\b", message)
    status = int(match[1]) if match else getattr(error, "status", None)
    if type(status) is int and 300 <= status < 600:
        return f"http_{status}"
    if "rate limit reached" in message:
        return "http_429"
    if isinstance(error, institutions.AdapterError) and "timed out" in message:
        return "timeout"
    if "unavailable" in message:
        return "unavailable"
    if "access challenge" in message:
        return "possible_challenge"
    if isinstance(error, (zenodo.AdapterError, openaire.AdapterError,
                          institutions.AdapterError)):
        return "failed_metadata"
    return "failed_adapter"


def identity(record, identifier):
    return (record["id"] == identifier and isinstance(record["title"], str)
            and bool(record["title"].strip()))


def zenodo_record(adapter, payload):
    def shared(url):
        if url != "https://zenodo.org/api/records/" + ZENODO_ID:
            raise ValueError("Unexpected record route")
        return payload

    record = adapter.fetch(ZENODO_ID, transport=shared)
    return (identity(record, ZENODO_ID) and record["doi"] == "10.5281/zenodo.25233199"
            and (adapter is zenodo or record["community"] == "eu"))


def graph_record():
    record = openaire.fetch(GRAPH_ID, transport=openaire.request_json)
    return (identity(record, GRAPH_ID) and record["provider"] == "OpenAIRE Graph"
            and "10.5281/zenodo.13856044" in record["dois"])


def repository_work(provider):
    work, source, landing = WORKS[provider]
    record = institutions.fetch(provider, work, transport=institutions.get)
    return (identity(record, work) and record["source_id"] == source and
            any(item["repository_link"] == landing for item in record["repository_locations"]))


def api_kit():
    # The anonymous Kit must run in its own interpreter, separate from file operations.
    proc = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "openosf_public.py"),
                           "kit", "fetch", "registration", "h79ws"],
                          cwd=ROOT, capture_output=True, timeout=16)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace"))
    record = json.loads(proc.stdout)
    return (identity(record, "h79ws") and record["kind"] == "registration"
            and record["withdrawn"] is False and bool(record["date_registered"]))


def file_metadata():
    # No CLI config, credential loading, transfer hosts or file contents.
    with OSF(api_only=True, max_requests=3, max_retries=0, timeout=12, trust_env=True) as client:
        project = client.project("ezcuj", kind="nodes")
        if project.id != "ezcuj" or project.attributes.get("public") is not True:
            return False
        item = project.storage().resolve("OSC2012.pdf")
        return (item.id == "553e69248c5e4a219919ea54" and item.provider == "osfstorage"
                and item.name == "OSC2012.pdf" and item.size == 216945)


def pku_record():
    identifier = "doi:10.18170/DVN/SXBFQM"
    item = institutions.fetch("pku", identifier, transport=institutions.get)
    return (identity(item, identifier) and item["version"] == "1.0"
            and item["source"] == "https://doi.org/10.18170/DVN/SXBFQM"
            and " ".join(item["title"].split()) == "Historical Monitoring Data Set of Air Pollution in Beijing")


def pku_status():
    # A socket timeout resets between reads. Bound the entire one-shot probe,
    # including DNS, TLS and a slow response body. Never fall back to a second GET.
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--pku-worker"],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return "timeout"
    except OSError:
        return "failed_adapter"
    label = proc.stdout.strip()
    if proc.returncode != int(label != b"passed") or not re.fullmatch(
            rb"passed|timeout|unavailable|possible_challenge|failed_metadata|failed_adapter|http_[345][0-9]{2}", label):
        return "failed_adapter"
    return label.decode("ascii")


def zenodo_profiles():
    results = {}
    # Share a single response and any transport failure across the two Zenodo profiles.
    try:
        payload = zenodo.request_json(zenodo.BASE + "/" + ZENODO_ID)
    except Exception as error:
        results["zenodo"] = results["eu"] = failure(error)
    else:
        results["zenodo"] = check(zenodo_record, zenodo, payload)
        results["eu"] = check(zenodo_record, eu, payload)
    return results


def same_host(first, second):
    # A challenge, outage or throttle stops the second request on this host.
    status = check(first)
    return status, check(second) if status in ("passed", "failed_metadata") else "skipped_upstream"


def run(*, include_pku=False):
    # Overlap independent hosts only. Keep a single request for Zenodo and EU.
    with ThreadPoolExecutor(max_workers=3) as pool:
        osf = pool.submit(same_host, api_kit, file_metadata)
        indexed = pool.submit(same_host, lambda: repository_work("utokyo"), lambda: repository_work("kyoto"))
        shared = pool.submit(zenodo_profiles)
        graph = pool.submit(check, graph_record)
        results = shared.result()
        results["openaire"] = graph.result()
        results["utokyo"], results["kyoto"] = indexed.result()
        results["api_kit"], results["openosf_files"] = osf.result()
    if include_pku:
        results["pku"] = pku_status()
    return results


def run_packaged(path, commit, *, include_pku=False):
    """Use the exact candidate public download for its four profiles.

    Build and compare in a disposable directory before importing any archive
    member. The separate PKU subprocess still uses the maintainer checkout.
    Do not run the main and packaged probes twice in the same window.
    """
    spec = importlib.util.spec_from_file_location(
        "institution_beta_builder", ROOT / "scripts/build_international_beta.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    names = ("zenodo", "eu", "openaire", "institutions")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        expected = builder.archive(root / "expected.zip", commit)
        path = Path(path)
        if not path.is_file() or path.stat().st_size != expected.stat().st_size:
            raise ValueError("Candidate archive differs from verified source")
        if path.read_bytes() != expected.read_bytes():
            raise ValueError("Candidate archive differs from verified source")
        # Extract the bytes we just independently generated and matched.
        extracted = root / "public"
        with ZipFile(expected) as z:
            z.extractall(extracted)
        previous_globals = {name: globals()[name] for name in names}
        previous_imports = {name: sys.modules.get(name) for name in names}
        try:
            for name in names:
                spec = importlib.util.spec_from_file_location(name, extracted / (name + ".py"))
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                spec.loader.exec_module(module)
                globals()[name] = module
            return run(include_pku=include_pku)
        finally:
            globals().update(previous_globals)
            for name, module in previous_imports.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module


def main(argv=()):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pku", action="store_true",
                        help="Check one fixed public Dataverse citation. No file reads or retries.")
    parser.add_argument("--international-beta", type=Path, help="Exact newly built candidate public beta ZIP")
    parser.add_argument("--source-commit", help="Verified source commit matching that candidate")
    options = parser.parse_args(argv)
    if bool(options.international_beta) != bool(options.source_commit):
        parser.error("Supply both --international-beta and --source-commit")
    if options.international_beta:
        try:
            results = run_packaged(options.international_beta, options.source_commit, include_pku=options.pku)
        except (ValueError, OSError):
            parser.exit(1, "Candidate beta release verification blocked by archive mismatch. No alternate probe.\n")
    else:
        results = run(include_pku=options.pku)
    gated = ["authenticated_writes"] if options.pku else ["pku", "authenticated_writes"]
    print(json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "live": results, "gated": gated,
                      "offline_suite": "scripts/check_offline.sh"}, sort_keys=True))
    return int(any(value != "passed" for value in results.values()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--pku-worker"]:
        status = check(pku_record)
        print(status)
        raise SystemExit(int(status != "passed"))
    raise SystemExit(main(sys.argv[1:]))
