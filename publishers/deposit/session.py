"""The deposit state contract, kept in a private local receipt.

local_review -> create_requested -> draft_created -> draft_verified -> submit_requested -> submitted -> published

Every write is recorded before it is sent. An unanswered write moves to needs_reconciliation, and only a
read from the provider moves it on. Creating a draft and submitting it each need their own approval code.
A code covers one exact payload, file list, account and destination, so any change makes it worthless.
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import packet as pk
from .adapters import names
from .transport import DepositError, Rejected, Uncertain, Unavailable

FORMAT = "osf-publisher/receipt-v1"
DONE = ("in_review", "processing", "published")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Receipt:
    """Private JSON file. It holds hashes, file names and state, never a token, title or description."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock = self.path.with_name(self.path.name + ".lock")
        self.data = None

    def __enter__(self):
        try:
            os.close(os.open(self.lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:
            raise Rejected("receipt_locked", name=self.lock.name) from None
        except OSError:
            raise Rejected("receipt_unwritable") from None
        try:
            if self.path.exists():
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(self.data, dict) or self.data.get("format") != FORMAT:
                    raise ValueError
        except (ValueError, OSError):
            self.lock.unlink()
            raise Rejected("receipt_unreadable") from None
        return self

    def __exit__(self, *_):
        self.lock.unlink(missing_ok=True)

    def save(self, state, **fields):
        self.data = {**(self.data or {"format": FORMAT, "events": []}), **fields, "state": state}
        self.data["events"] = [*self.data["events"], {"at": now(), "state": state}][-500:]
        tmp = self.path.with_name(self.path.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)


class Hashing:
    """Hash the bytes as they are sent. Some repositories report no checksum for a draft."""

    def __init__(self, handle):
        self.handle, self.sha = handle, hashlib.sha256()

    def read(self, size):
        block = self.handle.read(size)
        self.sha.update(block)
        return block


def code(value):
    text = pk.digest(value)[:12]
    return "-".join((text[:4], text[4:8], text[8:]))


def compare(packet, files, seen):
    """Check the provider's copy field by field: match, mismatch or not_reported. Unknown is never a match."""
    def check(field, expected, actual):
        return {"field": field, "result": "not_reported" if actual is None else
                "match" if expected == actual else "mismatch"}
    fold = lambda rows: rows and sorted(" ".join(sorted(str(n).replace(",", " ").split())) for n in rows)  # noqa: E731
    rows = [check("title", packet["title"], seen["title"]),
            check("creators", fold(names(packet)), fold(seen["creators"])),
            check("license", pk.LICENSES[packet["license"]], seen["license"]),
            check("visibility", packet["visibility"], seen["visibility"])]
    if packet["visibility"] == "embargoed":
        rows.append(check("embargo_until", packet["embargo_until"], seen["embargo_until"]))
    by_name = {}
    for f in seen["files"]:
        by_name.setdefault(f["name"], []).append(f)
    for f in files:
        found = by_name.pop(f["name"], [])
        if len(found) != 1 or found[0].get("complete") is False:
            rows.append({"field": "file", "name": f["name"], "result": "mismatch" if found else "missing"})
            continue
        got = found[0]
        size = got["size"] is None or int(got["size"]) == f["size"]
        sums = [f[k] == str(got[k]).lower() for k in ("sha256", "md5") if got.get(k)]
        rows.append({"field": "file", "name": f["name"], "result": "mismatch" if not size or not all(sums) else
                     "match" if sums else "not_reported"})
    rows += [{"field": "file", "name": str(n)[:240], "result": "unexpected"} for n in by_name]
    return rows


def ready(rows):
    return all(r["result"] in ("match", "not_reported") for r in rows)


class Session:
    def __init__(self, receipt, destination, origin, packet, files, adapter):
        self.receipt, self.destination, self.origin = receipt, destination, origin
        self.packet, self.files, self.adapter = packet, files, adapter

    def basis(self):
        return {"destination": self.destination["id"], "origin": self.origin, "platform": self.adapter.platform,
                "payload": self.adapter.payload(self.packet, self.adapter.options),
                "options": self.adapter.options, "visibility": self.packet["visibility"],
                "embargo": [self.packet.get("embargo_until"), self.packet.get("embargo_reason")],
                "files": pk.manifest(self.files)}

    def draft_code(self):
        return code({"action": "draft", **self.basis()})

    def _mine(self):
        data = self.receipt.data
        if not data:
            raise Rejected("receipt_missing")
        if data["plan"] != pk.digest(self.basis()):
            raise Rejected("receipt_other")
        return data

    def _write(self, step, action):
        """Run one recorded write. A refusal is final for this run; silence needs reconciliation."""
        try:
            return action()
        except Uncertain as error:
            self.receipt.save("needs_reconciliation", step=step, error=error.key)
            raise

    def draft(self, approval):
        """Create one private draft, upload the files and read everything back."""
        data = self.receipt.data
        if data and data["state"] != "local_review":
            raise Rejected("receipt_in_use", state=data["state"])
        if approval != self.draft_code():
            raise Rejected("approval_mismatch")
        self.adapter.preflight(self.packet)
        base = dict(destination=self.destination["id"], origin=self.origin, platform=self.adapter.platform,
                    plan=pk.digest(self.basis()), files=pk.manifest(self.files), draft_id=None, step="create",
                    error=None)
        self.receipt.save("create_requested", **base)
        try:
            ident = self._write("create", lambda: self.adapter.create(self.packet))
        except Rejected as error:
            self.receipt.save("local_review", step=None, error=error.key)
            raise
        self.receipt.save("draft_created", draft_id=ident)
        return self._fill(set())

    def _fill(self, present):
        ident = self.receipt.data["draft_id"]
        for row in self.files:
            if row["name"] in present:
                continue
            self.receipt.save("uploading", step="upload", error=None)
            with pk.open_checked(row["path"]) as handle:
                reader = Hashing(handle)
                self._write("upload", lambda: self.adapter.upload(ident, row, reader, self.packet))
            if reader.sha.hexdigest() != row["sha256"]:
                self.receipt.save("draft_mismatch", error="file_changed")
                raise Uncertain("file_changed")
            self.receipt.save("uploading", sent=[*self.receipt.data.get("sent", []), row["name"]])
        if self.packet["visibility"] == "embargoed":
            self.receipt.save("setting_access", step="access")
            self._write("access", lambda: self.adapter.finish(self.packet, ident, self.files))
        return self.verify()

    def resume(self, draft_id=None):
        """Continue after an interruption. Reads first, then adds only files the provider does not have."""
        data = self._mine()
        ident = data["draft_id"]
        if data["state"] not in ("create_requested", "draft_created", "uploading", "setting_access", "needs_reconciliation",
                                 "draft_mismatch") or data.get("step") == "submit":
            raise Rejected("receipt_in_use", state=data["state"])
        if ident is None:
            if not draft_id:
                raise Rejected("draft_id_needed")
            ident = self.adapter.check_id(draft_id)
        elif draft_id and draft_id != ident:
            raise Rejected("draft_id_other")
        seen = self.adapter.read(ident)
        if seen["state"] != "draft" or seen["title"] != self.packet["title"]:
            raise Rejected("draft_other")
        rows = compare(self.packet, self.files, seen)
        # Without a checksum from either side, a file with the right name proves nothing.
        sent = data.get("sent", [])
        if any(r["result"] in ("mismatch", "unexpected") or r["result"] == "not_reported" and r["name"] not in sent
               for r in rows if r["field"] == "file"):
            self.receipt.save("draft_mismatch", draft_id=ident, checks=rows)
            raise Rejected("draft_files_differ")
        if data["draft_id"] is None:
            self.receipt.save("draft_created", draft_id=ident)
        return self._fill({r["name"] for r in rows if r["field"] == "file" and r["result"] != "missing"})

    def reconcile(self):
        """List drafts that an unanswered create request may have left. Read only."""
        data = self._mine()
        if data["draft_id"]:
            return [data["draft_id"]]
        return self.adapter.candidates(self.packet["title"])

    def verify(self):
        data = self._mine()
        if not data["draft_id"]:
            raise Rejected("draft_id_needed")
        if data["state"] == "submitted":
            return self.status()
        seen = self.adapter.read(data["draft_id"])
        if seen["state"] in DONE:
            return self._submitted(seen)
        rows = compare(self.packet, self.files, seen)
        good = seen["state"] == "draft" and ready(rows)
        self.receipt.save("draft_verified" if good else "draft_mismatch", checks=rows, step=None, error=None,
                          url=seen["url"])
        return self.receipt.data

    def submit_code(self, action):
        data = self._mine()
        if action not in self.adapter.actions:
            raise Rejected("action_unsupported")
        if data["state"] != "draft_verified":
            raise Rejected("not_verified", state=data["state"])
        return code({"action": action, "draft": data["draft_id"], "checks": data["checks"],
                     "attempts": data.get("attempts", 0), **self.basis()})

    def submit(self, action, approval):
        """Send one verified draft once. The draft is read again right before the request."""
        expected = self.submit_code(action)
        if approval != expected:
            raise Rejected("approval_mismatch")
        before = self.verify()
        if before["state"] == "submitted":
            return before
        if self.submit_code(action) != expected:
            raise Rejected("approval_mismatch")
        ident = before["draft_id"]
        self.receipt.save("submit_requested", step="submit", action=action, attempts=before.get("attempts", 0) + 1)
        try:
            self._write("submit", lambda: self.adapter.submit(ident, action, self.packet))
        except Rejected as error:
            self.receipt.save("draft_verified", step=None, error=error.key)
            raise
        # The provider accepted the request. That alone does not show a public record.
        self.receipt.save("submitted", step=None, error=None, provider_state="unknown")
        try:
            return self.status()
        except (Unavailable, Rejected):
            return self.receipt.data

    def _submitted(self, seen):
        self.receipt.save("submitted", step=None, error=None, provider_state=seen["state"], url=seen["url"],
                          public_url=seen["public_url"], doi=seen["doi"], checked=now())
        return self.receipt.data

    def status(self):
        """Read what the provider reports now."""
        data = self._mine()
        if not data["draft_id"]:
            raise Rejected("draft_id_needed")
        seen = self.adapter.read(data["draft_id"])
        if seen["state"] in DONE:
            return self._submitted(seen)
        if data["state"] == "submitted":
            # Accepted earlier but still a draft: returned to the author, or not processed yet.
            self.receipt.save("submitted", provider_state=seen["state"], checked=now())
        elif data["state"] in ("submit_requested", "needs_reconciliation") and data.get("step") == "submit":
            return self.verify()
        return self.receipt.data


def reference(data, today=None):
    """A small Study Ledger file: destination and public result only. No title, file name or draft address."""
    if data.get("state") != "submitted":
        raise Rejected("not_submitted")
    public = data.get("provider_state") == "published"
    return {"format": "study-ledger/deposit-v1", "gateway": data["destination"],
            "status": data.get("provider_state", "unknown"), "checked": (data.get("checked") or now())[:10],
            "doi": data.get("doi") if public else None, "url": data.get("public_url") if public else None}


__all__ = ["Receipt", "Session", "DepositError", "compare", "ready", "reference", "code"]
