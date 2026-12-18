"""Compare two ways to read the same public project through osf_api. No file downloads."""
import argparse
import json
import platform
import statistics
import time
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

import osf_api as api

PROJECT = "ywsdm"
LIMIT = 3


def separate():
    return {"record": api.fetch("project", PROJECT),
            "contributors": api.contributors("project", PROJECT, LIMIT),
            "files": api.files("project", PROJECT, LIMIT)}


def bundled():
    return api.study("project", PROJECT, LIMIT)


def resolve_first():
    """Replay the request plan of osfclient 0.0.5 OSF.project for a known node."""
    guid = api._read(f"guids/{PROJECT}/")["data"]
    if not isinstance(guid, dict) or guid.get("type") != "nodes":
        raise api.OSFError("The fixture did not resolve to a node.")
    return direct()


def direct():
    return api.fetch("project", PROJECT)


class Meter:
    """Count public HTTP requests and payload bytes. Apply the same minimum gap to both."""
    def __init__(self, opener, interval=1.0):
        self.opener = opener
        self.interval = interval
        self.last_start = float("-inf")

    def open(self, request, timeout):
        if (not request.full_url.startswith((api._BASE + "nodes/" + PROJECT + "/",
                                             api._BASE + "guids/" + PROJECT + "/"))
                or request.get_method() != "GET" or request.has_header("Authorization")):
            raise api.OSFError("Outside the public benchmark.")
        delay = self.last_start + self.interval - time.perf_counter()
        if delay > 0:
            start = time.perf_counter()
            time.sleep(delay)
            self.wait += time.perf_counter() - start
        self.last_start = time.perf_counter()
        self.calls += 1
        try:
            with self.opener(request, timeout=timeout) as response:
                body = response.read(api._MAX_BYTES + 1)
        except HTTPError as exc:
            # The public GUID route returned a redirect during the initial test.
            # Simulate resolution only for this exact fixture and destination.
            # Never send a request to an arbitrary Location.
            if not (exc.code == 302 and request.full_url == api._BASE + f"guids/{PROJECT}/"
                    and exc.headers.get("Location") == api._BASE + f"nodes/{PROJECT}/"):
                raise
            with exc:
                self.size += len(exc.read(api._MAX_BYTES + 1))
            self.redirects += 1
            fixed = Request(api._BASE + f"nodes/{PROJECT}/", headers=dict(request.header_items()))
            return self.open(fixed, timeout)
        self.size += len(body)
        return BytesIO(body)

    def measure(self, operation):
        self.calls = self.size = self.wait = self.redirects = 0
        with patch.object(api._http, "open", self.open):
            start = time.perf_counter()
            output = operation()
            elapsed = time.perf_counter() - start
        return output, {"gets": self.calls, **({"guid_redirects": self.redirects} if self.redirects else {}), "body_bytes": self.size,
                        "wall_ms": round(1000 * elapsed, 2),
                        "active_ms": round(1000 * (elapsed - self.wait), 2)}


def benchmark(pairs, meter, *, lookup=False):
    if type(pairs) is not int or not 1 <= pairs <= 4:
        raise ValueError("Choose one to four pairs.")
    report = {"utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
              "project": PROJECT, "limit": LIMIT, "min_start_gap_s": meter.interval, "pairs": []}
    left, right = (resolve_first, direct) if lookup else (separate, bundled)
    a, b = left.__name__, right.__name__
    expected = (3, 1) if lookup else (5, 3)
    if lookup:
        report.pop("limit")
        report["comparison"] = "Request plan only, both use osf_api transport and parser"
    for i in range(pairs):
        row, outputs = {}, {}
        order = (left, right) if i % 2 == 0 else (right, left)
        row["first"] = order[0].__name__
        for operation in order:
            try:
                outputs[operation.__name__], row[operation.__name__] = meter.measure(operation)
            except api.OSFError as exc:
                report["stopped"] = str(exc)
                report["failed_arm"] = operation.__name__
                report["completed_arms_in_partial_pair"] = row
                return report
        row["equal"] = outputs[a] == outputs[b]
        row["expected_reads"] = (row[a]["gets"], row[b]["gets"]) == expected
        report["pairs"].append(row)
        if not row["equal"] or not row["expected_reads"]:
            report["stopped"] = "Outputs or request counts differ from expectations. Inspect before interpreting."
            return report
    for arm in (a, b):
        report[arm] = {key: statistics.median(r[arm][key] for r in report["pairs"])
                       for key in ("gets", "body_bytes", "wall_ms", "active_ms")}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, choices=range(1, 5), default=2,
                        help="8 live reads per study pair or 4 for lookup. Alternates order.")
    parser.add_argument("--lookup", action="store_true",
                        help="Compare GUID resolution plus node lookup with a typed node lookup.")
    args = parser.parse_args()
    receipt = benchmark(args.pairs, Meter(api._http.open), lookup=args.lookup)
    print(json.dumps(receipt, indent=2))
    raise SystemExit(int("stopped" in receipt))
