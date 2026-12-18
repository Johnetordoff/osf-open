"""Pure, clock-injected project policy. The caller supplies observed permissions."""

from dataclasses import dataclass
from datetime import date

from .exceptions import PolicyError


CREATE_STOP = date(2026, 11, 16)
CONTENT_STOP = date(2027, 2, 19)
FILE_WRITES = frozenset({"osf.nodes.data_write", "osf.nodes.full_write", "osf.full_write"})
FILE_READS = FILE_WRITES | {"osf.nodes.data_read", "osf.nodes.full_read", "osf.full_read"}
READ = frozenset({"list", "fetch", "geturl", "clone"})
CREATE = frozenset({"new_project", "new_component"})
WRITE = frozenset({"create_file", "mkdir", "update_file", "remove_file"})


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str

    def enforce(self, operation):
        if not self.allowed:
            raise PolicyError(self.reason, operation=operation)


def decide(operation, *, today, resource="nodes", public=False, actor="anonymous",
           permissions=(), scopes=(), capability=None, official=True, opt_in=False):
    """Evaluate one dispatch. Unknown dates/capability block official writes.

    A credential is deliberate. Rejected credentials never imply public access.
    Separate Registries, Preprints, admin and provider APIs need their own policy.
    """
    if resource not in {"nodes", "registrations", "components", "addons"}:
        return Decision(False, "Unknown resource or unrelated service")
    if actor not in {"anonymous", "verified"}:
        return Decision(False, "Credential unavailable for this deployment")
    if capability is False:
        return Decision(False, "Operation unavailable on this server")
    if operation in READ:
        if actor == "anonymous":
            return Decision(bool(public), "Public access" if public else "Private record")
        if not (FILE_READS.intersection(scopes) and
                {"read", "write", "admin"}.intersection(permissions)):
            return Decision(False, "File read permission is required")
        return Decision(True, "Read permitted")
    eligibility = write_eligibility(operation, today=today, resource=resource,
                                    permissions=permissions, official=official,
                                    opt_in=opt_in, capability=capability)
    if not eligibility.allowed:
        return eligibility
    grants = {"osf.full_write"} if operation in CREATE else FILE_WRITES
    if actor != "verified" or not grants.intersection(scopes):
        return Decision(False, "No verified grant covers this operation")
    return Decision(True, "Write permitted")


def write_eligibility(operation, *, today, resource, permissions, capability, official, opt_in):
    """Reject non-writable resources before identity lookup, never authorize by itself."""
    if resource not in {"nodes", "registrations", "components", "addons"}:
        return Decision(False, "Unknown resource or unrelated service")
    if operation not in WRITE | CREATE:
        return Decision(False, "Unsupported mutation")
    if resource == "registrations":
        return Decision(False, "Frozen registration files cannot be modified")
    if official:
        if today is None:
            return Decision(False, "OSF transition date is uncertain")
        if operation in CREATE and today >= CREATE_STOP:
            return Decision(False, "OSF project and component creation stopped on 2026-11-16")
        if today >= CONTENT_STOP:
            return Decision(False, "OSF project content is read-only from 2027-02-19. "
                            "Choose a local export or authorize a separate destination.")
    if not opt_in or capability is not True:
        return Decision(False, "Require explicit write opt-in and a confirmed capability")
    if not {"write", "admin"}.intersection(permissions):
        return Decision(False, "An authorized writer is required")
    return Decision(True, "Eligible for grant verification")

