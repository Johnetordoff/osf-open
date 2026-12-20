"""Offline OpenOSF/legacy paired worker matrix with explicit outcomes.

Run with Python 3.12+ from the source root:
python -I -S -B client_worker_benchmark.py --reference /path/to/OpenOSF-Client-Kit
No network, credentials, OSF mutations, or shared client/session across workers.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
JOBS = 8
WORKERS = (1, 2, 4, 8)
SCENARIOS = (
    ("zero-delay", 0, 0, None),
    ("latency", 1, 0, None),
    ("latency-loss-quota", 1, 1, 6),
)


def preflight():
    os.environ.clear()
    sys.path.insert(0, str(ROOT))
    from client_benchmark import no_network
    sys.addaudithook(no_network)


class SimulatedRefusal(Exception):
    pass


def make_session(job, latency_ms, loss_jobs, quota):
    from client_tests.fixtures import TreeSession, WB

    class BoundedSession(TreeSession):
        def __init__(self):
            super().__init__(4, latency=latency_ms / 1000)
            self.attempts = 0
            self.active = False

        def get(self, url, *, stream=False, **kwargs):
            if self.active:
                self.attempts += 1
                if quota is not None and self.attempts > quota:
                    raise SimulatedRefusal("quota")
                if job < loss_jobs and url.startswith(WB) and stream:
                    raise SimulatedRefusal("loss")
            return super().get(url, stream=stream, **kwargs)

    return BoundedSession()


def prepare(factory, legacy, job, scenario):
    from client_tests.fixtures import GUID
    _, latency_ms, loss_jobs, quota = scenario
    session = make_session(job, latency_ms, loss_jobs, quota)
    if legacy:
        client = factory()
        client.session = session
    else:
        client = factory(session=session)
    return client, session


def task(factory, legacy, job, scenario, warm=None):
    from client_benchmark import BinaryBuffer
    from client_tests.fixtures import GUID, WEB
    # New isolated client and session each job. Warm means store/model metadata
    # resolved before timed execution; it does not claim connection pooling.
    if warm is None:
        client, session = prepare(factory, legacy, job, scenario)
        store = None
    else:
        client, session, store = warm
    session.active = True
    folder = f"d{job % 4:03d}"
    path = folder + "/item.bin"
    dest = BinaryBuffer()
    try:
        if store is None:
            store = client.project(GUID).storage()
        if legacy:
            record = next(item for item in store.files if item.path == "/" + path)
            view = record._html_url
        else:
            record = store.resolve(path)
            view = record.html_url
        record.write_to(dest)
    except SimulatedRefusal as exc:
        if dest.getvalue():
            raise AssertionError("Refused job left payload bytes")
        return {"job": job, "outcome": str(exc), "attempts": session.attempts}
    expected = session.tree[folder]["item.bin"]
    if view != WEB + "view/" + folder + "/" or dest.getvalue() != expected:
        raise AssertionError("Wrong file or payload")
    if any(method != "GET" for method, _ in session.calls):
        raise AssertionError("Unexpected mutation")
    return {"job": job, "outcome": "ok", "attempts": session.attempts,
            "sha256": hashlib.sha256(dest.getvalue()).hexdigest()}


def wave(factory, legacy, workers, scenario, warm):
    from client_tests.fixtures import GUID
    prepared = {}
    if warm:
        for j in range(JOBS):
            client, session = prepare(factory, legacy, j, scenario)
            prepared[j] = client, session, client.project(GUID).storage()
    with ThreadPoolExecutor(workers) as pool:
        # Pool construction is excluded consistently; all submitted work and
        # scheduling are measured, one isolated job per fixture.
        start = time.perf_counter_ns()
        futures = [pool.submit(task, factory, legacy, j, scenario, prepared.get(j))
                   for j in range(JOBS)]
        result = [f.result() for f in futures]
        elapsed = time.perf_counter_ns() - start
    return {"elapsed_ns": elapsed, "jobs": result}


def summarize(trials):
    values = sorted(t["elapsed_ns"] for t in trials)
    outcomes = {s: sum(j["outcome"] == s for t in trials for j in t["jobs"])
                for s in ("ok", "loss", "quota")}
    return {"pairs": len(values), "median_ms": statistics.median(values) / 1e6,
            "p95_ms": values[math.ceil(len(values) * .95) - 1] / 1e6,
            "outcomes": outcomes, "attempts": sum(j["attempts"] for t in trials for j in t["jobs"]),
            "samples_ns": values}


def run(reference, pairs):
    from client_benchmark import load_reference
    from openosf import OSF
    with tempfile.TemporaryDirectory() as temp:
        legacy = load_reference(reference, Path(temp))
        output = []
        for workers in WORKERS:
          for warm in (False, True):
            for scenario in SCENARIOS:
                results = {"openosf": [], "legacy": []}
                equal = 0
                for i in range(pairs):
                    arms = (("openosf", OSF, False), ("legacy", legacy, True))
                    if i % 2:
                        arms = arms[::-1]
                    pair = {}
                    for name, factory, old in arms:
                        pair[name] = wave(factory, old, workers, scenario, warm)
                        results[name].append(pair[name])
                    # Equal output means matching outcome and payload for every
                    # job, not necessarily the same number of requests.
                    sig = lambda wave: [(j["outcome"], j.get("sha256")) for j in wave["jobs"]]
                    equal += sig(pair["openosf"]) == sig(pair["legacy"])
                new, old = (summarize(results[k]) for k in ("openosf", "legacy"))
                output.append({"workers": workers, "temperature": "warm-store" if warm else "cold-client",
                    "scenario": scenario[0], "latency_ms": scenario[1], "loss_jobs_of_8": scenario[2],
                    "quota_attempts_per_job": scenario[3], "equal_pairs": equal,
                    "openosf": new, "legacy": old,
                    "median_delta_pct": (100*(new["median_ms"]/old["median_ms"]-1)) if equal==pairs else None})
        return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--pairs", type=int, default=30)
    args = parser.parse_args()
    if not 1 <= args.pairs <= 30:
        parser.error("pairs must be 1–30")
    preflight()
    result = run(args.reference.resolve(), args.pairs)
    print(json.dumps({"scope": "Synthetic isolated jobs, no network. Loss aborts first payload attempt; quota is a local per-job attempt cap. Warm store metadata preparation excluded; no pooling/real network claim. Unequal outcome pairs cannot establish speed improvement.", "jobs_per_wave": JOBS, "pairs_per_variant": args.pairs,
        "variants": result, "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/"openosf").glob("*.py"))}}, indent=2))


if __name__ == "__main__":
    main()
