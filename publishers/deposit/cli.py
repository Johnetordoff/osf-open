"""Prepare, check and, once a repository is qualified, deposit research from the author's own computer."""
import argparse
import getpass
import json
import os
import sys

from . import destinations, handoff
from . import packet as pk
from .adapters import ADAPTERS
from .messages import catalog, pick, say
from .session import Receipt, Session, reference
from .transport import DepositError, Rejected, Secret, Uncertain

TOKEN = "OSF_PUBLISHER_TOKEN"
LEDGER_KIND = {"article": "article", "dataset": "dataset", "software": "software", "thesis": "thesis", "other": "other"}


def from_ledger(raw):
    """Start a packet from a Study Ledger draft. Free text it cannot map safely is left for the author."""
    try:
        data = json.loads(raw)
        meta, dest = data["metadata"], data["destination"]["id"]
        if data["format"] != "study-ledger/submission-draft-v1" or not isinstance(meta, dict):
            raise ValueError
    except (ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        raise Rejected("ledger_draft_invalid") from None
    destinations.find(dest)
    text = {k: v.strip() for k, v in meta.items() if isinstance(v, str) and v.strip()}
    people = []
    for name in filter(None, (n.strip() for n in text.get("creators", "").replace("\n", ";").split(";"))):
        family, comma, given = name.partition(",")
        # "Family, Given" is unambiguous. Anything else stays whole for the author to split.
        people.append({"family": family.strip(), "given": given.strip()} if comma and given.strip() else {"family": name})
    packet = {"format": pk.FORMAT, "destination": dest, "title": text.get("title", ""), "creators": people,
              "description": text.get("note", ""), "kind": LEDGER_KIND.get(text.get("kind"), ""),
              "license": text["license"] if text.get("license") in pk.LICENSES else "", "visibility": "",
              "keywords": [], "options": {}, "confirm": {name: False for name in pk.CONFIRM}}
    return packet


def template(dest):
    return {"format": pk.FORMAT, "destination": dest["id"], "title": "", "creators": [{"family": "", "given": "", "orcid": None,
            "affiliation": None, "email": None}], "description": "", "kind": "", "keywords": [], "subjects": [], "license": "",
            "visibility": "", "publication_date": None, "contact": None, "related": [],
            "options": dict(dest["api"].get("options", {})) if dest.get("api") else {},
            "confirm": {name: False for name in pk.CONFIRM}}


def issues(packet, dest, files):
    out = pk.problems(packet)
    adapter = ADAPTERS.get(dest.get("adapter"))
    # Platform checks assume a well-formed packet, so report basic errors first.
    if adapter and not any(code == "invalid" for code, _ in out):
        out += [p for p in adapter.problems(packet, packet.get("options") or {}, files) if p not in out]
    return out


def token(origin, lang):
    value = os.environ.pop(TOKEN, None)
    if not value:
        if not sys.stdin.isatty():
            raise Rejected("terminal_needed")
        value = getpass.getpass(say(lang, "token_prompt", origin=origin))
    return Secret(value.strip())


def show(session_data, lang, out):
    state = session_data["state"]
    if state == "submitted":
        out(say(lang, "s_" + session_data.get("provider_state", "unknown")))
    elif "s_" + state in catalog()["text"]:
        out(say(lang, "s_" + state))
    else:
        out(say(lang, "s_other", state=state))
    rows = session_data.get("checks") or []
    label = lambda r: r.get("name") or say(lang, "f_" + r["field"])  # noqa: E731
    unknown = [label(r) for r in rows if r["result"] == "not_reported"]
    wrong = [label(r) for r in rows if r["result"] not in ("match", "not_reported")]
    if unknown:
        out(say(lang, "not_reported", fields=", ".join(unknown)))
    if wrong:
        out(say(lang, "differs", fields=", ".join(wrong)))
    for key in ("url", "public_url", "doi"):
        if session_data.get(key):
            out(f"{key}: {session_data[key]}")


def parser():
    p = argparse.ArgumentParser(prog="publish.py", description=__doc__)
    p.add_argument("--lang", help="en, es, fr, ar, ru or zh-hans")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("find", help="search the 187 campuses. No network")
    c.add_argument("query", nargs="*")
    c.add_argument("--class", dest="kind", choices=destinations.CLASSES)
    c = sub.add_parser("new", help="write a blank packet, or one started from a Study Ledger draft")
    c.add_argument("source", help="destination ID, or a study-ledger-draft.json file")
    c.add_argument("--out", required=True)
    for name, text in (("check", "check the details and files. No network"),
                       ("sheet", "write an offline deposit folder for any destination"),
                       ("draft", "create one private draft at a qualified repository or its test site"),
                       ("resume", "continue an interrupted draft after reading it back"),
                       ("reconcile", "look for a draft after an unanswered request. Read only"),
                       ("verify", "compare the private draft with your details and files. Read only"),
                       ("status", "read the current state. Read only"),
                       ("submit", "send a verified draft once. A person must type the code")):
        c = sub.add_parser(name, help=text)
        c.add_argument("packet")
        c.add_argument("--file", action="append", default=[], dest="files")
        if name == "sheet":
            c.add_argument("--out", required=True)
        elif name != "check":
            c.add_argument("--receipt", required=True)
            c.add_argument("--sandbox", action="store_true", help="use the platform's official test site")
        if name == "draft":
            c.add_argument("--approve", help="the code shown by a first run without it")
        if name == "resume":
            c.add_argument("--draft-id")
        if name == "submit":
            c.add_argument("--action", required=True, choices=("review", "publish"))
    c = sub.add_parser("ledger", help="write a public-result file for Study Ledger from a receipt")
    c.add_argument("receipt")
    c.add_argument("--out", required=True)
    return p


def save(path, value):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError:
        raise Rejected("receipt_unwritable") from None
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def read(path, limit=pk.MAX_PACKET):
    with pk.open_checked(path) as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise Rejected("packet_too_large")
    return raw


def run(args, lang, out, ask=input, opener=None):
    if args.command == "find":
        for campus, dest in destinations.search(" ".join(args.query), args.kind):
            out(f"{dest['id']}  {campus['name']} · {dest['name']}  [{dest['class']}]")
        return 0
    if args.command == "new":
        if os.path.exists(args.source):
            packet = from_ledger(read(args.source))
        else:
            packet = template(destinations.find(args.source)[1])
        save(args.out, packet)
        out(say(lang, "written", path=args.out))
        return 0
    if args.command == "ledger":
        try:
            data = json.loads(read(args.receipt, 4 * 1024 * 1024))
            if data.get("format") != "osf-publisher/receipt-v1":
                raise ValueError
        except (ValueError, AttributeError, UnicodeError, RecursionError):
            raise Rejected("receipt_unreadable") from None
        save(args.out, reference(data))
        out(say(lang, "written", path=args.out))
        return 0

    packet = pk.load(read(args.packet))
    campus, dest = destinations.find(packet.get("destination"))
    files = pk.scan(args.files)
    found = issues(packet, dest, files)
    if args.command == "sheet":
        if any(code == "invalid" for code, _ in found):
            for code, field in found:
                out(say(lang, code, field=field))
            return 1
        folder = handoff.write(args.out, campus, dest, packet, files, found, lang)
        out(say(lang, "written", path=str(folder / "deposit.html")))
        out(say(lang, "nothing_sent"))
        return 0
    if args.command != "check" and not files:
        found.append(("missing", "files"))
    if found:
        for code, field in found:
            out(say(lang, code, field=field))
        return 1
    if args.command == "check":
        out(say(lang, "ready"))
        out(say(lang, "class_" + dest["class"]))
        return 0

    origin = destinations.target(dest, args.sandbox)
    kind = ADAPTERS[dest["adapter"]]
    options = packet.get("options") or {}
    if args.command == "draft" and not args.approve:
        plan = Session(None, dest, origin, packet, files, kind(origin, Secret("not-used-offline"), options))
        out(say(lang, "plan_draft", origin=origin, count=len(files), code=plan.draft_code()))
        return 0
    if args.command == "submit" and args.action not in kind.actions:
        raise Rejected("action_unsupported")
    with Receipt(args.receipt) as receipt:
        session = Session(receipt, dest, origin, packet, files, kind(origin, token(origin, lang), options, opener))
        if args.command == "draft":
            data = session.draft(args.approve)
        elif args.command == "resume":
            data = session.resume(args.draft_id)
        elif args.command == "reconcile":
            ids = session.reconcile()
            out(say(lang, "candidates_manual") if ids is None else
                say(lang, "candidates", ids=", ".join(ids)) if ids else say(lang, "candidates_none"))
            return 0
        elif args.command == "verify":
            data = session.verify()
        elif args.command == "status":
            data = session.status()
        else:
            # A program must not approve this step, so there is no flag for it.
            if ask is input and not sys.stdin.isatty():
                raise Rejected("terminal_needed")
            expected = session.submit_code(args.action)
            show(receipt.data, lang, out)
            out(say(lang, "plan_" + args.action))
            typed = ask(say(lang, "type_code", code=expected)).strip()
            if not typed:
                out(say(lang, "stopped"))
                return 0
            data = session.submit(args.action, typed)
        show(data, lang, out)
        return 0 if data["state"] in ("draft_verified", "submitted") else 1


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    lang = pick(args.lang)
    try:
        return run(args, lang, print)
    except Uncertain as error:
        print(say(lang, error.key, **error.params), say(lang, "uncertain"), sep="\n", file=sys.stderr)
        return 3
    except DepositError as error:
        print(say(lang, error.key, **error.params), file=sys.stderr)
        return 2


__all__ = ["main", "run"]
