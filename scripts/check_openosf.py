"""Bounded, opt-in server checks. Never write to production."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openosf import OSF, __version__
from openosf.exceptions import OSFException, HTTPError
from openosf.session import OSFSession


PUBLIC = {
    "production": ("ezcuj", "OSC2012.pdf",
                   "2450eb9ff3db92a1bff370368b0552b270bd4b5ca0745b773c37d2662f94df8e"),
    "uat1": ("ryukg", "osf_selenium_test_file.txt",
             "2b922e842c9af4528d850169a53a53c639e26cd56e185d502ebc925dc1efb135"),
}


def require(ok):
    if not ok:
        raise ValueError("Fixture, identity or result failed validation")


class Digest:
    mode = "wb"

    def __init__(self, limit):
        self.sha, self.n, self.limit = hashlib.sha256(), 0, limit

    def write(self, block):
        self.n += len(block)
        require(self.n <= self.limit)
        self.sha.update(block)
        return len(block)


def verify(file, digest, limit):
    sink = Digest(limit)
    file.write_to(sink)
    require(sink.sha.hexdigest() == digest)
    return sink.n


def public(session, profile, report):
    if profile == "test":
        report.update(operation="discovery")
        with session.get(session.base_url) as response:
            report.update(status=response.status_code)
            if response.status_code != 200:
                raise HTTPError("Server discovery unavailable", status=response.status_code)
            require(isinstance(response.json(), dict))
        return
    guid, name, digest = PUBLIC[profile]
    client = OSF(session=session)
    project = client.project(guid)
    require(project.attributes.get("public") is True)
    item = project.storage().resolve(name)
    require(item.hashes.get("sha256") == digest and 0 <= item.size < 1024 * 1024)
    report.update(operation="public_fetch", project=guid, name=name, url=item.html_url)
    report.update(bytes=verify(item, digest, 1024 * 1024), sha256=digest)


def private(session, observer, profile, project_id, expected_user, sentinel_sha, report):
    """Run only on a dedicated private test project. No user-supplied write paths."""
    from openosf.session import PROFILES
    require(profile in ("uat1", "test") and session.profile == observer.profile == PROFILES[profile])
    require(project_id and expected_user and project_id not in {v[0] for v in PUBLIC.values()})
    require(len(sentinel_sha) == 64 and all(c in "0123456789abcdef" for c in sentinel_sha))

    def verified_store(connection):
        connection.verify_grants()
        require(connection.subject == expected_user)
        node = OSF(session=connection).project(project_id)
        require(node.kind == "nodes" and node.attributes.get("public") is False
                and "admin" in node.attributes.get("current_user_permissions", ()))
        store = node.storage()
        sentinel = store.resolve("openosf-sentinel.txt")
        verify(sentinel, sentinel_sha, 4096)
        return store

    store = verified_store(session)
    initial = {f.id for f in store.files}
    require(len(initial) == 1)
    name = "openosf-check-" + secrets.token_hex(12) + ".bin"
    report.update(operation="private_roundtrip", generated_name=name,
                  cleanup="Check the generated name if the server response was interrupted.")
    payload = secrets.token_bytes(512)
    digest = hashlib.sha256(payload).hexdigest()
    # Never retry an uncertain write. Only delete a verified test object.
    store.create_file(name, io.BytesIO(b""))
    zero = store.resolve(name)
    require(zero.id not in initial and zero.size == 0 and zero.name == name)
    try:
        store.create_file(name, io.BytesIO(b"conflict"))
    except FileExistsError:
        pass
    else:
        raise ValueError("Expected file conflict")
    store.create_file(name, io.BytesIO(payload), update=True)
    require(store.last_action == "updated")
    store.create_file(name, io.BytesIO(payload), update=True)
    require(store.last_action == "skipped")
    independent = verified_store(observer).resolve(name)
    require(independent.id == zero.id)
    verify(independent, digest, len(payload))
    fresh = store.resolve(name)
    require(fresh.id == zero.id and fresh.name == name)
    verify(fresh, digest, len(payload))
    fresh.remove()
    final = verified_store(observer)
    require({f.id for f in final.files} == initial)
    report.update(bytes=len(payload), cleanup="sentinel and original file inventory verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("production", "uat1", "test"), required=True)
    parser.add_argument("--trust-env", action="store_true")
    parser.add_argument("--private-write", action="store_true",
                        help="Use a pre-provisioned disposable private sandbox. No production.")
    opts = parser.parse_args()
    kwargs = dict(profile=opts.profile, timeout=18, max_retries=0 if opts.private_write else 1,
                  retry_throttled_reads=not opts.private_write, trust_env=opts.trust_env)
    report = dict(start_utc=datetime.now(timezone.utc).isoformat(), version=__version__,
                  profile=opts.profile, requested_write=opts.private_write, passed=False)
    sessions = []
    try:
        if opts.private_write:
            report["operation"] = "verify_sandbox"
            if opts.profile == "production":
                report["blocked"] = "production_writes_disabled"
            require(opts.profile in ("test", "uat1"))
            prefix = "OPENOSF_" + opts.profile.upper() + "_"
            token, project, user, digest = [os.getenv(prefix + name, "") for name in
                                            ("TOKEN", "SANDBOX_ID", "USER_ID", "SENTINEL_SHA256")]
            if not all([token, project, user, digest]):
                report["blocked"] = "sandbox_configuration_missing"
                raise ValueError
            for writer in (True, False):
                sessions.append(OSFSession(token=token, allow_write=writer, max_requests=48, **kwargs))
            private(*sessions, opts.profile, project, user, digest, report)
        else:
            sessions.append(OSFSession(max_requests=10, **kwargs))
            public(sessions[0], opts.profile, report)
        report["passed"] = True
    except (OSFException, OSError, ValueError, TypeError) as error:
        report.update(error=type(error).__name__, status=getattr(error, "status", None)
                      or report.get("status"), retry_after=getattr(error, "retry_after", None))
        if report["status"] in (502, 503, 504):
            report["blocked"] = "selected_service_unavailable"
        elif report["status"] == 429:
            report["blocked"] = "server_cooldown"
    finally:
        report["requests"] = sum(s.request_count for s in sessions)
        for session in sessions:
            session.close()
        print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
