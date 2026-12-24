"""Local metadata packet and file manifest. No network access.

The packet is plain JSON so an author can keep it, move it or type it into any repository by hand.
"""
import hashlib
import json
import os
import re
import stat
import unicodedata
from datetime import date

from .transport import CHUNK, Rejected

FORMAT = "osf-publisher/packet-v1"
KINDS = ("article", "preprint", "dataset", "software", "thesis", "other")
VISIBILITY = ("public", "embargoed", "restricted")
CONFIRM = ("rights", "contributors", "destination", "sensitive", "fees")
# SPDX id -> canonical deed address. Provider-specific names and ids are looked up from this address.
LICENSES = {
    "CC0-1.0": "creativecommons.org/publicdomain/zero/1.0",
    "CC-BY-4.0": "creativecommons.org/licenses/by/4.0",
    "CC-BY-SA-4.0": "creativecommons.org/licenses/by-sa/4.0",
    "CC-BY-NC-4.0": "creativecommons.org/licenses/by-nc/4.0",
    "CC-BY-ND-4.0": "creativecommons.org/licenses/by-nd/4.0",
    "CC-BY-NC-SA-4.0": "creativecommons.org/licenses/by-nc-sa/4.0",
    "CC-BY-NC-ND-4.0": "creativecommons.org/licenses/by-nc-nd/4.0",
    "MIT": "opensource.org/licenses/mit",
    "Apache-2.0": "www.apache.org/licenses/license-2.0",
    "GPL-3.0-or-later": "www.gnu.org/licenses/gpl-3.0",
}
FIELDS = {"format", "destination", "title", "creators", "description", "kind", "language", "keywords", "subjects",
          "license", "visibility", "embargo_until", "embargo_reason", "publication_date", "contact", "related",
          "options", "confirm", "study_ledger"}
TEXT = {"title": 500, "description": 30000, "language": 12, "license": 40, "visibility": 20, "embargo_until": 10,
        "embargo_reason": 500, "publication_date": 10, "destination": 80, "study_ledger": 200, "kind": 20}
CREATOR = {"family", "given", "orcid", "affiliation", "email"}
OPTIONS = {"collection": str, "community": str, "publisher": str, "categories": list, "field_of_science": str,
           "funders": list, "resource_type": str}
MAX_PACKET, MAX_FILES, MAX_FILE = 256 * 1024, 100, 2 * 1024 ** 3
EMAIL = re.compile(r"[^\s@<>\"]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,63}")
# Files that usually hold sign-in details. An author can rename or remove a false match.
PRIVATE_NAMES = re.compile(r"(?i)^(?:\.env.*|\.netrc|\.git-credentials|\.npmrc|\.pypirc|id_(?:rsa|dsa|ecdsa|ed25519)"
                           r"|credentials(?:\..*)?|.*\.(?:pem|key|p12|pfx|kdbx|keystore))$")


def _text(value, limit=500):
    return (isinstance(value, str) and 0 < len(value.strip()) and len(value) <= limit
            and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]", value))


def orcid(value):
    """Return the bare iD if the ISO 7064 check digit is right."""
    match = isinstance(value, str) and re.fullmatch(
        r"(?:https://orcid\.org/)?(\d{4}-\d{4}-\d{4}-\d{3}[\dX])", value)
    if not match:
        return None
    total = 0
    for digit in match[1].replace("-", "")[:-1]:
        total = (total + int(digit)) * 2
    check = (12 - total % 11) % 11
    return match[1] if match[1][-1] == ("X" if check == 10 else str(check)) else None


def _date(value):
    try:
        return date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d\d-\d\d", value) else None
    except ValueError:
        return None


def load(raw):
    """Parse untrusted packet bytes. Duplicate keys and unknown fields are refused, never ignored."""
    if len(raw) > MAX_PACKET:
        raise Rejected("packet_too_large")

    def unique(pairs):
        if len({k for k, _ in pairs}) != len(pairs):
            raise ValueError
        return dict(pairs)
    try:
        data = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, UnicodeError, RecursionError):
        raise Rejected("packet_unreadable") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise Rejected("packet_format")
    if set(data) - FIELDS:
        raise Rejected("packet_unknown_field")
    return data


def problems(packet, today=None):
    """Return [(code, field)] for everything the author must fix. Never guesses a value."""
    today, out = today or date.today(), []
    bad = lambda code, field: out.append((code, field))  # noqa: E731
    for field in ("destination", "title", "description", "kind", "license", "visibility"):
        if not packet.get(field):
            bad("missing", field)
    for field, limit in TEXT.items():
        if packet.get(field) and not _text(packet[field], limit):
            bad("invalid", field)
    if packet.get("kind") and packet["kind"] not in KINDS:
        bad("invalid", "kind")
    if packet.get("license") and packet["license"] not in LICENSES:
        bad("license_unknown", "license")
    if packet.get("language") and not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}", str(packet["language"])):
        bad("invalid", "language")
    if packet.get("visibility") and packet["visibility"] not in VISIBILITY:
        bad("invalid", "visibility")
    until = _date(str(packet.get("embargo_until") or ""))
    if packet.get("visibility") == "embargoed":
        if not packet.get("embargo_until"):
            bad("missing", "embargo_until")
        elif not until or until <= today:
            bad("embargo_date", "embargo_until")
    elif packet.get("embargo_until"):
        bad("embargo_unused", "embargo_until")
    if packet.get("publication_date") and not _date(str(packet["publication_date"])):
        bad("invalid", "publication_date")

    creators = packet.get("creators")
    if not creators:
        bad("missing", "creators")
    elif not isinstance(creators, list) or len(creators) > 200:
        bad("invalid", "creators")
    else:
        for n, person in enumerate(creators, 1):
            field = f"creators[{n}]"
            if (not isinstance(person, dict) or set(person) - CREATOR or not _text(person.get("family"), 200)
                    or any(v is not None and not _text(v, 300) for v in person.values())):
                bad("invalid", field)
                continue
            if person.get("orcid") and not orcid(person["orcid"]):
                bad("orcid", field)
            if person.get("email") and not EMAIL.fullmatch(person["email"]):
                bad("invalid", field)
    contact = packet.get("contact")
    if contact is not None and (not isinstance(contact, dict) or set(contact) - {"name", "email"}
                                or not _text(contact.get("name"), 200) or not isinstance(contact.get("email"), str)
                                or not EMAIL.fullmatch(contact["email"])):
        bad("invalid", "contact")
    for field in ("keywords", "subjects", "related"):
        rows = packet.get(field, [])
        if not isinstance(rows, list) or len(rows) > 100 or not all(_text(r, 300) for r in rows):
            bad("invalid", field)
        elif field == "related" and not all(re.fullmatch(r"10\.\d{4,9}/[^\s<>\"]{1,200}", r) for r in rows):
            bad("related_doi", field)
    options = packet.get("options", {})
    if (not isinstance(options, dict) or set(options) - set(OPTIONS)
            or any(type(v) is not OPTIONS[k] for k, v in options.items())
            or any(isinstance(v, str) and not re.fullmatch(r"[\w .,:&()'/-]{1,120}", v) for v in options.values())
            or any(type(n) is not int or n < 1 for n in options.get("categories", []))
            or any(not _text(f, 200) for f in options.get("funders", []))):
        bad("invalid", "options")
    confirm = packet.get("confirm", {})
    if not isinstance(confirm, dict) or set(confirm) - set(CONFIRM) or any(type(v) is not bool for v in confirm.values()):
        bad("invalid", "confirm")
    else:
        for name in CONFIRM:
            if confirm.get(name) is not True:
                bad("confirm_" + name, "confirm." + name)
    return out


def scan(paths):
    """Hash each file once. Symlinks, folders, duplicate names and likely credential files are refused."""
    rows, seen = [], set()
    if len(paths) > MAX_FILES:
        raise Rejected("too_many_files", limit=MAX_FILES)
    for path in paths:
        name = os.path.basename(os.fspath(path))
        key = unicodedata.normalize("NFC", name).casefold()
        if (not name or name in (".", "..") or len(name.encode("utf-8", "replace")) > 240
                or re.search(r"[\x00-\x1f\x7f/\\\ud800-\udfff]", name)):
            raise Rejected("file_name")
        if PRIVATE_NAMES.fullmatch(name):
            raise Rejected("file_private", name=name)
        if key in seen:
            raise Rejected("file_duplicate", name=name)
        seen.add(key)
        with open_checked(path) as handle:
            size, sha, md5 = 0, hashlib.sha256(), hashlib.md5(usedforsecurity=False)
            while block := handle.read(CHUNK):
                size += len(block)
                sha.update(block)
                md5.update(block)
        if not 0 < size <= MAX_FILE:
            raise Rejected("file_size", name=name)
        rows.append({"name": name, "size": size, "sha256": sha.hexdigest(), "md5": md5.hexdigest(),
                     "path": os.path.abspath(path)})
    return rows


def open_checked(path):
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
                     | getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0))
    except OSError:
        raise Rejected("file_unreadable", name=os.path.basename(os.fspath(path))) from None
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise Rejected("file_unreadable", name=os.path.basename(os.fspath(path)))
    return os.fdopen(fd, "rb")


def manifest(rows):
    return [{k: r[k] for k in ("name", "size", "sha256", "md5")} for r in rows]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def license_key(url):
    """Compare license addresses without scheme, trailing slash, legalcode suffix or .html/.txt."""
    text = re.sub(r"^https?://", "", str(url or "").strip().lower())
    return re.sub(r"(?:/legalcode.*|/deed.*|-standalone)?(?:\.(?:html|txt|php))?/?$", "", text)
