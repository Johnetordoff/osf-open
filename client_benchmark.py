"""Run offline from the source root with Python 3.12+ on POSIX.

    python3 -B client_benchmark.py
    python3 -B client_benchmark.py --reference /path/to/OpenOSF-Client-Kit --bulk --large

The optional reference is the extracted engineering kit of December 18, 2026.
Only its pinned probe and 13 hash-verified upstream modules are loaded. Both
implementations use identical synthetic sessions. Timings cover Python lookup,
model creation and payload copying without HTTP, CLI startup or rate sleeps.
--bulk also exercises the actual CLI on disk. --large uses generated zeros.
"""
import argparse
import contextlib
import hashlib
import io
import json
import math
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
PROBE_SHA = "f00bca8fd4a1bcf9b04849702a47e1838fef1c80b631e51641f01768b20133ff"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def no_network(event, args):
    if event.startswith("socket."):
        raise AssertionError("Benchmark network access is disabled")


def load_reference(kit, staging):
    from types import ModuleType
    probe = (kit / "legacy_probe.py").read_bytes()
    check(hashlib.sha256(probe).hexdigest() == PROBE_SHA, "Unrecognized reference kit")
    reference = ModuleType("pinned_probe")
    exec(compile(probe, "legacy_probe.py", "exec"), vars(reference))
    reference.stage(kit / "src", staging)
    sys.path.insert(0, str(staging))
    reference.stub("requests", Session=reference.FixtureSession,
                   exceptions=reference.stub("requests.exceptions", ConnectionError=ConnectionError))
    reference.stub("six", PY2=False, PY3=True)
    reference.stub("tqdm", tqdm=reference.Progress)
    import osfclient
    check(Path(osfclient.__file__).resolve().is_relative_to(staging), "Wrong reference import")
    return osfclient.OSF


class BinaryBuffer(io.BytesIO):
    mode = "wb"


def trial(factory, legacy, folders, position, op, delay_ms):
    from client_tests.fixtures import API, GUID, WEB, TreeSession

    session = TreeSession(folders, latency=delay_ms / 1000)
    if legacy:
        client = factory()
        client.session = session
    else:
        client = factory(session=session)
    folder = f"d{position:03d}"
    path = folder + "/item.bin"
    dest = BinaryBuffer()
    cpu_start = time.process_time_ns()
    start = time.perf_counter_ns()
    store = client.project(GUID).storage()
    if legacy:
        record = next(item for item in store.files if item.path == "/" + path)
        view = record._html_url
    else:
        record = store.resolve(path)
        view = record.html_url
    if op == "fetch":
        record.write_to(dest)
    ns = time.perf_counter_ns() - start
    cpu_ns = time.process_time_ns() - cpu_start
    expected = session.tree[folder]["item.bin"] if op == "fetch" else b""
    check(view == WEB + "view/" + folder + "/" and dest.getvalue() == expected, "Output mismatch")
    check(session.body_gets == int(op == "fetch"), "Unexpected payload requests")
    check(all(method == "GET" for method, _ in session.calls), "Unexpected write")
    pages = sum(url.startswith(API + "dir/") for _, url in session.calls)
    check(pages == (folders - position if legacy else 1), "Unrelated child pages")
    check(len(session.calls) == 4 + pages + session.body_gets, "Request budget changed")
    return ns, cpu_ns, len(session.calls)


def summarize(rows):
    elapsed = sorted(item[0] for item in rows)
    return {"trials": len(rows), "gets": rows[0][2],
            "p50_ms": round(statistics.median(elapsed) / 1e6, 6),
            "p95_ms": round(elapsed[math.ceil(.95 * len(rows)) - 1] / 1e6, 6),
            "p50_cpu_ms": round(statistics.median(item[1] for item in rows) / 1e6, 6),
            "elapsed_ns": [item[0] for item in rows], "cpu_ns": [item[1] for item in rows]}


def compare(client, reference, trials):
    engines = {"openosf": client}
    if reference:
        engines["legacy"] = reference
    for folders, index, op, ms in [(100, 0, "fetch", 0), (100, 0, "geturl", 0),
                                   (100, 50, "fetch", 0), (100, 99, "fetch", 0),
                                   (1, 0, "fetch", 0), (1, 0, "fetch", 1),
                                   (100, 0, "fetch", 1)]:
        rows = {k: [] for k in engines}
        for number in range(-1, trials):
            for name in (list(engines) if number % 2 == 0 else reversed(engines)):
                result = trial(engines[name], name == "legacy", folders, index, op, ms)
                if number >= 0:  # First pair warms imports only. Each session is cold.
                    rows[name].append(result)
        item = {"folders": folders, "target_index": index, "operation": op,
                "injected_ms_per_get": ms, **{k: summarize(v) for k, v in rows.items()}}
        if reference:
            change = 100 * (item["openosf"]["p50_ms"] / item["legacy"]["p50_ms"] - 1)
            item["median_delta_pct"] = round(change, 2)
        yield item


class DigestSink:
    mode = "wb"

    def __init__(self):
        self.total = 0
        self.digest = hashlib.sha256()
        self.first_ns = None

    def write(self, data):
        if not self.total:
            self.first_ns = time.perf_counter_ns()
        self.total += len(data)
        self.digest.update(data)
        return len(data)


def stream(client, size):
    from client_tests.fixtures import GUID, ZERO_DIGESTS, TreeSession

    def rss():
        # Linux getrusage may include a parent high water mark before exec.
        # /proc/self/status is reset on exec and uses KiB.
        if sys.platform == "linux" and Path("/proc/self/status").is_file():
            for line in Path("/proc/self/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)

    session = TreeSession(1, size=size)
    sink = DigestSink()
    initial = rss()
    cpu = time.process_time()
    start = time.perf_counter_ns()
    file = client(session=session).project(GUID).storage().resolve("d000/item.bin")
    file.write_to(sink)
    elapsed = (time.perf_counter_ns() - start) / 1e9
    cpu = time.process_time() - cpu
    peak = rss()
    check(sink.total == size and sink.digest.hexdigest() == ZERO_DIGESTS[size], "Corrupt stream")
    return {"bytes": size, "gets": len(session.calls), "seconds": elapsed, "cpu_seconds": cpu,
            "sha256": sink.digest.hexdigest(), "MiB_per_second": round(size / elapsed / 2**20, 2),
            "first_write_ms": round((sink.first_ns - start) / 1e6, 3), "prior_peak_rss": initial,
            "peak_rss": peak, "peak_increase_bytes": peak - initial,
            "within_32_MiB_increase": peak - initial <= 32 << 20}


def bulk(client, root):
    from client_tests.fixtures import API, GUID, TreeSession
    from openosf import cli
    session = TreeSession(100, 100)
    clone = []
    with contextlib.chdir(root):
        for name, expected in [("new", 10000), ("unchanged", 0), ("one change", 1)]:
            if name == "one change":
                session.tree["d050"]["item050.bin"] = b"updated"
            session.body_gets = 0
            session.calls.clear()
            stderr = io.StringIO()
            with patch.object(cli, "OSF", return_value=client(session=session)), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                start = time.perf_counter()
                status = cli.main(["-p", GUID, "clone", "-U", "out"])
                elapsed = time.perf_counter() - start
            check(status == 0, stderr.getvalue()[-300:])
            base = Path("out/osfstorage")
            check(sum(1 for p in base.rglob("*") if p.is_file()) == 10000, "Unexpected file count")
            for directory, files in session.tree.items():
                for filename, data in files.items():
                    check((base / directory / filename).read_bytes() == data, "Clone diverged")
            check(session.body_gets == expected, "Transferred unchanged bodies")
            dirs = sum(url.startswith(API + "dir/") for method, url in session.calls)
            check(dirs == 100, "Redundant directory reads")
            clone.append({"stage": name, "seconds": elapsed, "payloads": session.body_gets,
                          "folder_pages": dirs, "total_requests": len(session.calls)})
    upload = []
    session = TreeSession(10, 0)
    for name, expected in [("new", 1000), ("unchanged", 0), ("one change", 1)]:
        session.calls.clear()
        start = time.perf_counter()
        store = client(session=session).project(GUID).storage()
        with store.bulk():
            for i in range(1000):
                folder, filename = f"d{i//100:03d}", f"{i}.bin"
                data = b"changed" if name == "one change" and i == 500 else str(i).encode()
                store.create_file(folder + "/" + filename, BinaryBuffer(data), update=True)
                check(session.tree[folder][filename] == data, "Upload diverged")
        elapsed = time.perf_counter() - start
        puts = sum(method == "PUT" for method, _ in session.calls)
        check(puts == expected, "Unexpected payload uploads")
        upload.append({"stage": name, "seconds": elapsed, "puts": puts,
                       "total_requests": len(session.calls),
                       "folder_pages": sum(url.startswith(API + "dir/") for _, url in session.calls)})
    return {"clone": clone, "upload": upload}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--large", action="store_true")
    parser.add_argument("--bulk", action="store_true")
    parser.add_argument("--stream-size", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    check(args.trials > 0, "Positive number of trials required")
    os.environ.clear()
    sys.addaudithook(no_network)
    sys.path.insert(0, str(ROOT))
    from openosf import OSF
    from client_tests.fixtures import ZERO_DIGESTS
    if args.stream_size:
        print(json.dumps(stream(OSF, args.stream_size)))
        return
    receipt = {
        "scope": "Synthetic transport. Model lookup with cold clients. One warmup pair, then alternating order. "
                 "No real HTTP, user credentials, rate sleeps or live speed claims. Payloads are verified.",
        "python": sys.version.split()[0], "platform": sys.platform, "utc": time.strftime("%FT%TZ", time.gmtime()),
        "legacy": "411497f67aae457a238f0b91ef864d38d6879918" if args.reference else None,
        "fixture": "Single root page in ascending order. Target index zero is last for legacy LIFO traversal. "
                   "First, middle and last index variants test ordering sensitivity. Optional 1 ms delay is "
                   "a local sleep per GET. Values include timer jitter. Verified digests use generated streams.",
        "benchmark_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256((ROOT / "client_tests/fixtures.py").read_bytes()).hexdigest(),
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted((ROOT / "openosf").glob("*.py"))},
    }
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        legacy = load_reference(args.reference.resolve(), root) if args.reference else None
        receipt["lookup"] = list(compare(OSF, legacy, args.trials))
        if args.bulk:
            receipt["bulk"] = bulk(OSF, root)
    if args.large:
        receipt["streams"] = [
            json.loads(subprocess.check_output(
                [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--stream-size", str(size)],
                env={}, timeout=300)) for size in ZERO_DIGESTS]
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    if sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode:
        main()
    else:
        sys.exit(subprocess.call(
            [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), *sys.argv[1:]],
            stdin=subprocess.DEVNULL, env={}))

