"""The surveyed R1 destinations and the rule on where a live write may go."""
import json
import re
import unicodedata
from functools import cache
from pathlib import Path

from .transport import Rejected

HERE = Path(__file__).resolve().parent
CLASSES = ("api", "mediated", "manual", "unverified")
# Official public test sites. Each needs its own test account and token. Figshare offers none to the public.
SANDBOX = {"dataverse": "https://demo.dataverse.org", "inveniordm": "https://sandbox.zenodo.org",
           "dryad": "https://sandbox.datadryad.org"}


@cache
def campuses():
    return json.loads((HERE / "routes.json").read_text(encoding="utf-8"))["campuses"]


@cache
def _index():
    return {d["id"]: (c, d) for c in campuses() for d in c["destinations"]}


def find(ident):
    if ident not in _index():
        raise Rejected("destination_unknown")
    return _index()[ident]


def fold(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", text.casefold()).strip()


def search(query="", kind=None):
    words = fold(query).split()
    rows = []
    for campus, dest in _index().values():
        text = fold(" ".join((campus["id"], campus["name"], *campus["aliases"], dest["name"])))
        if all(w in text for w in words) and kind in (None, dest["class"]):
            rows.append((campus, dest))
    return rows


@cache
def qualified():
    """Origins cleared for live drafts, each with dated evidence. Empty until a real test-site run is reviewed."""
    return json.loads((HERE / "qualification.json").read_text(encoding="utf-8"))["origins"]


def target(dest, sandbox=False):
    """Return the origin for a live call. A campus site stays closed until it is qualified."""
    if dest["class"] != "api" or not dest.get("adapter"):
        raise Rejected("no_adapter")
    if sandbox:
        if dest["adapter"] not in SANDBOX:
            raise Rejected("no_sandbox")
        return SANDBOX[dest["adapter"]]
    origin = dest["api"]["origin"]
    if qualified().get(origin, {}).get("adapter") != dest["adapter"]:
        raise Rejected("not_qualified")
    return origin
