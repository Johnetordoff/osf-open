"""Try the deposit code on an official test site with made-up data. It never submits or publishes.

python3 publishers/trial.py dataverse --collection my-trial
python3 publishers/trial.py zenodo
python3 publishers/trial.py dryad

One run creates one private draft, stops before the second file, resumes from the receipt and reads everything back.
The token is typed at a hidden prompt or taken once from OSF_PUBLISHER_TOKEN. The report holds no token or draft address.
"""
import argparse
import platform
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from deposit import cli, destinations
from deposit import packet as pk
from deposit.adapters import ADAPTERS
from deposit.session import Receipt, Session
from deposit.transport import DepositError, Rejected, Uncertain

SITES = {"dataverse": "dataverse", "zenodo": "inveniordm", "dryad": "dryad"}
# Dryad needs a complete author. This is ORCID's own fictitious example person.
CARBERRY = {"family": "Carberry", "given": "Josiah", "orcid": "0000-0002-1825-0097", "affiliation": "Example Lab",
            "email": "trial@example.org"}


def packet(site, dest, collection=None):
    today = datetime.now(timezone.utc).date().isoformat()
    options = {"dataverse": {"collection": collection}, "zenodo": {"publisher": "Open Scholarship Framework trial"},
               "dryad": {"field_of_science": "Computer and information sciences", "funders": ["N/A"]}}[site]
    return {"format": pk.FORMAT, "destination": dest["id"], "kind": "dataset", "license": "CC0-1.0", "visibility": "public",
            "title": f"Open Scholarship Framework Publisher trial {today} (synthetic, not research)",
            "creators": [CARBERRY if site == "dryad" else {"family": "Example", "given": "Trial"}], "publication_date": today,
            "description": "Synthetic record made to check the Publisher tool on an official test site. It holds no research data.",
            "keywords": ["software test", "synthetic", "not research"], "subjects": ["Other"], "options": options,
            "contact": {"name": "Trial Example", "email": "trial@example.org"},
            "confirm": {name: True for name in pk.CONFIRM}}


def run(site, token, collection=None, opener=None, out=print):
    """Return True only if the draft was interrupted, resumed and then matched. Only a Dryad file may lack a checksum."""
    kind = SITES[site]
    # Any surveyed destination on the platform works here. The origin is always the platform's test site.
    dest = next(d for _, d in destinations.search(kind="api") if d["adapter"] == kind)
    origin = destinations.target(dest, sandbox=True)
    data = packet(site, dest, collection)
    out(f"Test site: {origin}")
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder, "trial-data.csv"), Path(folder, "trial-notes.txt")]
        paths[0].write_bytes(b"id,value\n1,synthetic\n2,synthetic\n")
        paths[1].write_bytes(b"Synthetic test file. Not research.\n")
        files = pk.scan([str(p) for p in paths])
        found = cli.issues(data, dest, files)
        if found:
            raise Rejected(*found[0][:1], field=found[0][1])
        make = lambda: ADAPTERS[kind](origin, token, data["options"], opener)  # noqa: E731
        first, sent = make(), []
        upload = first.upload

        def stop_early(draft, row, handle, details):
            if sent:
                raise Uncertain("connection_failed")
            sent.append(row["name"])
            return upload(draft, row, handle, details)
        first.upload = stop_early
        path = Path(folder, "receipt.json")
        with Receipt(path) as receipt:
            session = Session(receipt, dest, origin, data, files, first)
            try:
                session.draft(session.draft_code())
            except Uncertain:
                if receipt.data["step"] != "upload" or not sent:
                    raise
            out(f"Draft created, one of two files sent, then stopped on purpose: {receipt.data['state']}")
        # A new session has only the receipt, as after a crash.
        with Receipt(path) as receipt:
            session = Session(receipt, dest, origin, data, files, make())
            session.resume()
            out(f"Resumed: {receipt.data['state']}")
            result = session.verify()
            for row in result["checks"]:
                out(f"  {row.get('name') or row['field']}: {row['result']}")
            out(f"Read back again: {result['state']}")
            # Dryad gives no checksum for a draft. Its file rows then stand for name and size only.
            unread = [r for r in result["checks"] if r["result"] == "not_reported" and r["field"] == "file"] if site == "dryad" else []
            if unread:
                out("Dryad reported no checksum, so only the name and size of each file were compared.")
            return result["state"] == "draft_verified" and all(r["result"] == "match" or r in unread for r in result["checks"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("site", choices=SITES)
    parser.add_argument("--collection", help="Dataverse only: the last part of a collection's address")
    args = parser.parse_args()
    if args.site == "dataverse" and not args.collection:
        parser.error("Dataverse needs --collection")
    print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, Python {platform.python_version()}", flush=True)
    try:
        passed = run(args.site, cli.token(destinations.SANDBOX[SITES[args.site]], "en"), args.collection)
    except DepositError as error:
        print(cli.say("en", error.key, **error.params))
        passed = False
    print("PASS: one private draft, not submitted or published." if passed else "FAIL: see the lines above.")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
