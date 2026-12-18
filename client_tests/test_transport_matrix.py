"""Exercise the dispatch policy from an external JSON-lines scenario stream.

From the project directory, pipe expand_policy.py --jsonl through
python -m client_tests.test_transport_matrix and check the recorded decisions
with expand_policy.py --check. Expected fields are never used.
"""
import json
import sys
import unittest
from datetime import date

from openosf.exceptions import PolicyError
from openosf.policy import decide


DATES = {
    "before_creation_stop": date(2026, 11, 15),
    "creation_stop": date(2026, 11, 16),
    "editable_existing": date(2027, 2, 18),
    "content_stop": date(2027, 2, 19),
    "after_content_stop": date(2027, 2, 20),
    "uncertain_cutover": None,
}
RESOURCES = {
    "public_node": "nodes", "private_node": "nodes", "private_component": "components",
    "eligible_parent": "nodes", "frozen_registration": "registrations",
    "existing_private_addon": "addons",
}
CAPABILITY = {"available": True, "unconfirmed": None, "server_denied": False}
METHOD = {"list": "GET", "geturl": "GET", "clone": "GET", "fetch": "GET", "mkdir": "PUT",
          "remove_file": "DELETE", "create_file": "PUT", "update_file": "PUT",
          "new_project": "POST", "new_component": "POST"}


class Recorder:
    def __init__(self):
        self.mutations = []

    def dispatch(self, operation, **context):
        verdict = decide(operation, **context)
        verdict.enforce(operation)
        if METHOD[operation] != "GET":
            self.mutations.append(METHOD[operation])


def observe(record):
    who = record["principal"]
    actor, roles, grants = "verified", ["read"], ["osf.full_read"]
    if who == "anonymous":
        actor, roles, grants = "anonymous", [], []
    elif who in {"wrong_origin", "revoked"}:
        actor = "invalid"
    elif who == "profile_only":
        grants = ["osf.users.profile_read"]
    elif who.startswith(("pat_", "oauth_")):
        if "_writer_" in who:
            roles.append("write")
        if "_admin_" in who:
            roles.append("admin")
        if who.endswith("_write_grant"):
            grants = ["osf.full_write"]
    else:
        raise ValueError("Unknown test principal")
    recorder = Recorder()
    try:
        recorder.dispatch(record["operation"], today=DATES[record["phase"]],
                          resource=RESOURCES[record["resource"]],
                          public=record["resource"] == "public_node", actor=actor,
                          permissions=roles, scopes=grants, opt_in=True,
                          capability=CAPABILITY[record["capability"]])
    except PolicyError:
        outcome = "deny"
    else:
        outcome = "allow"
    return {"id": record["id"], "actual": outcome, "mutation_calls": len(recorder.mutations)}


class DispatchTests(unittest.TestCase):
    def test_T01_T03_O03_O07(self):
        admission = dict(id="1", phase="editable_existing", resource="private_component",
                         principal="oauth_writer_write_grant", operation="update_file",
                         capability="available")
        self.assertEqual(observe(admission)["mutation_calls"], 1)
        for patch in ({"principal": "oauth_writer_read_grant"}, {"capability": "unconfirmed"},
                      {"principal": "pat_reader"}, {"phase": "content_stop"},
                      {"operation": "new_component"}, {"resource": "frozen_registration"}):
            self.assertEqual(observe(admission | patch), {"id": "1", "actual": "deny",
                                                         "mutation_calls": 0})


if __name__ == "__main__":
    for line in sys.stdin:
        raw = json.loads(line)
        row = {key: raw[key] for key in ("id", "phase", "resource", "principal",
                                         "capability", "operation")}
        print(json.dumps(observe(row)))

