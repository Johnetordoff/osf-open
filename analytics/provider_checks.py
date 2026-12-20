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
from runpy import run_path
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
cooldown = run_path(str(Path(__file__).with_name("cooldown.py")))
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


def classify(error, label, deadlines):
    result = failure(error)
    if result in ("http_429", "http_503") and deadlines is not None and label:
        # The packaged adapters deliberately suppress transport details.
        # Inspect only a typed HTTP cause, never an arbitrary error string.
        cause = error.__context__
        source = cause if isinstance(cause, HTTPError) and cause.code == int(result[-3:]) else error
        delay = getattr(source, "retry_after", None)
        if delay is None and getattr(source, "headers", None):
            delay = source.headers.get("Retry-After")
        deadline = cooldown["utc_deadline"](delay)
        if deadline:
            deadlines[label] = deadline
    return result


def check(operation, *args, deadlines=None, label=None):
    """Keep checking independent providers. Never print an exception or response."""
    try:
        return "passed" if operation(*args) else "failed_metadata"
    except Exception as error:
        return classify(error, label, deadlines)


def failure(error):
    status = getattr(error, "status", None)
    if type(status) is int and 300 <= status < 600:
        return f"http_{status}"
    if isinstance(error, (OSError, TransportError, subprocess.TimeoutExpired)):
        return "unavailable"
    message = str(error)
    match = re.search(r"\bHTTP ([345]\d\d)\b", message)
    if match:
        return f"http_{int(match[1])}"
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
        message = proc.stderr.decode("utf-8", errors="replace").strip()
        error = RuntimeError(message)
        match = re.fullmatch(r"OSF (?:rate limit reached|returned HTTP 503)\. Retry after ([0-9]{1,12}) seconds\.", message)
        if match:
            error.retry_after = int(match[1])
        raise error
    record = json.loads(proc.stdout)
    return (identity(record, "h79ws") and record["kind"] == "registration"
            and record["withdrawn"] is False and bool(record["date_registered"]))


def file_metadata():
    # No CLI config, credential loading, transfer hosts or file contents.
    with OSF(api_only=True, max_requests=3, max_retries=0, timeout=12, trust_env=True) as client:
        project = client.project("ezcuj", kind="nodes")
        if project.id != "ezcuj" or project.attributes.get("public") is not True:
            return False
        try:
            item = project.storage().resolve("OSC2012.pdf")
        except (FileNotFoundError, IsADirectoryError):
            return False
        return (item.id == "553e69248c5e4a219919ea54" and item.provider == "osfstorage"
                and item.name == "OSC2012.pdf" and item.size == 216945)


def pku_record():
    identifier = "doi:10.18170/DVN/SXBFQM"
    item = institutions.fetch("pku", identifier, transport=institutions.get)
    return (identity(item, identifier) and item["version"] == "1.0"
            and item["source"] == "https://doi.org/10.18170/DVN/SXBFQM"
            and " ".join(item["title"].split()) == "Historical Monitoring Data Set of Air Pollution in Beijing")


def pku_status(deadlines=None):
    # A socket timeout resets between reads. Bound the entire one-shot probe,
    # including DNS, TLS and a slow response body. Never fall back to a second GET.
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--pku-worker"],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return "timeout"
    except OSError:
        return "failed_adapter"
    label, _, stamp = proc.stdout.strip().partition(b" ")
    if proc.returncode != int(label != b"passed") or not re.fullmatch(
            rb"passed|timeout|unavailable|possible_challenge|failed_metadata|failed_adapter|http_[345][0-9]{2}", label):
        return "failed_adapter"
    if stamp:
        if label not in (b"http_429", b"http_503") or len(stamp) > 40:
            return "failed_adapter"
        try:
            due = cooldown["parse_utc"](stamp.decode("ascii")).isoformat()
        except (ValueError, OverflowError):
            return "failed_adapter"
        if deadlines is not None:
            deadlines["pku"] = due
    return label.decode("ascii")


def zenodo_profiles(deadlines=None):
    results = {}
    # Share a single response and any transport failure across the two Zenodo profiles.
    try:
        payload = zenodo.request_json(zenodo.BASE + "/" + ZENODO_ID)
    except Exception as error:
        results["zenodo"] = results["eu"] = classify(error, "zenodo", deadlines)
    else:
        results["zenodo"] = check(zenodo_record, zenodo, payload)
        results["eu"] = check(zenodo_record, eu, payload)
    return results


def same_host(first, second, *, labels=(None, None), deadlines=None):
    # A challenge, outage or throttle stops the second request on this host.
    status = check(first, label=labels[0], deadlines=deadlines)
    if status not in ("passed", "failed_metadata"):
        return status, "skipped_upstream"
    return status, check(second, label=labels[1], deadlines=deadlines)


def run(*, include_pku=False, osf_not_before=None, deadlines=None, not_before=None):
    # Overlap independent hosts only. Keep a single request for Zenodo and EU.
    now = datetime.now(timezone.utc)
    holds = dict(not_before or {}, osf=osf_not_before)
    held = {name for name, due in holds.items() if due and due > now}
    # Replacing a checkpoint with the latest report must not shorten a hold.
    if deadlines is not None:
        shared_labels = {"openalex": ("utokyo", "kyoto"), "osf": ("api_kit", "openosf_files"),
                         "zenodo": ("zenodo", "eu")}
        for host in held:
            for label in shared_labels.get(host, (host,)):
                deadlines[label] = holds[host].isoformat()
    skipped = ("skipped_cooldown", "skipped_cooldown")
    with ThreadPoolExecutor(max_workers=3) as pool:
        osf = None
        if "osf" not in held:
            osf = pool.submit(same_host, api_kit, file_metadata,
                              labels=("api_kit", "openosf_files"), deadlines=deadlines)
        indexed = None if "openalex" in held else pool.submit(
            same_host, lambda: repository_work("utokyo"), lambda: repository_work("kyoto"),
            labels=("utokyo", "kyoto"), deadlines=deadlines)
        shared = None if "zenodo" in held else pool.submit(zenodo_profiles, deadlines)
        graph = None if "openaire" in held else pool.submit(check, graph_record, label="openaire", deadlines=deadlines)
        results = shared.result() if shared else dict.fromkeys(("zenodo", "eu"), "skipped_cooldown")
        results["openaire"] = graph.result() if graph else "skipped_cooldown"
        results["utokyo"], results["kyoto"] = indexed.result() if indexed else skipped
        results["api_kit"], results["openosf_files"] = osf.result() if osf else skipped
    if include_pku:
        results["pku"] = "skipped_cooldown" if "pku" in held else pku_status(deadlines)
    return results


def run_packaged(path, commit, *, include_pku=False, **window):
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
            return run(include_pku=include_pku, **window)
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
    parser.add_argument("--osf-not-before", type=cooldown["parse_utc"],
                        help="Defer the shared OSF API Kit and file checks until this UTC instant.")
    hosts = ("openalex", "openaire", "zenodo", "pku")
    for host in hosts:
        parser.add_argument(f"--{host}-not-before", type=cooldown["parse_utc"],
                            help=f"Defer reads on {host} until this UTC instant.")
    options = parser.parse_args(argv)
    deadlines = {}
    window = dict(include_pku=options.pku, osf_not_before=options.osf_not_before, deadlines=deadlines,
                  not_before={host: getattr(options, host + "_not_before") for host in hosts})
    if bool(options.international_beta) != bool(options.source_commit):
        parser.error("Supply both --international-beta and --source-commit")
    if options.international_beta:
        try:
            results = run_packaged(options.international_beta, options.source_commit, **window)
        except (ValueError, OSError):
            parser.exit(1, "Candidate beta release verification blocked by archive mismatch. No alternate probe.\n")
    else:
        results = run(**window)
    gated = ["authenticated_writes"] if options.pku else ["pku", "authenticated_writes"]
    print(json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "live": results, "gated": gated, "retry_not_before": deadlines,
                      "offline_suite": "scripts/check_offline.sh"}, sort_keys=True))
    return int(any(value != "passed" for value in results.values()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--pku-worker"]:
        deadlines = {}
        status = check(pku_record, label="pku", deadlines=deadlines)
        print(status, *deadlines.values())
        raise SystemExit(int(status != "passed"))
    raise SystemExit(main(sys.argv[1:]))
