"""Local-only publication preparation. No provider calls, credentials or writes."""
import argparse
import json
import sys
from types import MappingProxyType

PROVIDERS = MappingProxyType({
    "osf-preprints": {
        "title": "OSF Preprints", "docs": "https://help.osf.io/article/376-preprints-home-page",
        "required": ("title", "authors", "abstract", "community", "subjects", "license", "file_names"),
        "notes": ["Check the selected community accepts submissions and the manuscript is original/authorized.",
                  "OSF preprints are moderated; pending submission is not public.",
                  "Content wholly or mostly AI-generated is not appropriate under OSF preprint policy."],
    },
    "osf-registrations": {
        "title": "OSF Registrations", "docs": "https://help.osf.io/article/330-create-a-preregistration",
        "required": ("title", "authors", "registry", "registration_template", "research_plan", "visibility"),
        "notes": ["Check the exact registry and registration schema; this packet is not a completed schema response.",
                  "Check embargo, anonymization, contributors and files before submission. Registration is an archival commitment."],
    },
    "harvard-dataverse": {
        "title": "Harvard Dataverse", "docs": "https://guides.dataverse.org/en/latest/api/native-api.html",
        "required": ("title", "authors", "description", "subjects", "dataverse_collection", "contact", "file_names", "visibility"),
        "notes": ["Verify collection alias and deposit rights at Harvard Dataverse; other Dataverse installations are separate.",
                  "Check required metadata and file restrictions in the selected collection. Creation is not publication.",
                  "Do not provide access tokens or upload files here."],
    },
    "figshare": {
        "title": "Figshare", "docs": "https://docs.figshare.com/v2/",
        "required": ("title", "authors", "description", "resource_type", "license", "subjects", "file_names", "visibility"),
        "notes": ["Verify account and institution-specific article creation and publish permissions.",
                  "Check item type, categories, license, access/embargo and file rights; a private article is not a published record."],
    },
    "zenodo": {
        "title": "Zenodo", "docs": "https://developers.zenodo.org/",
        "required": ("title", "authors", "description", "resource_type", "license", "file_names", "visibility"),
        "notes": ["Confirm production vs sandbox and exact resource type, file rights, access and community.",
                  "Sandbox and production credentials are separate; draft write and publish permissions differ."],
    },
})
COMMON = frozenset(("title", "authors", "abstract", "community", "subjects", "license", "file_names",
                    "registry", "registration_template", "research_plan", "visibility", "description", "dataverse_collection", "contact",
                    "resource_type", "related_identifiers", "study_ledger_reference",
                    "rights_confirmed", "contributors_confirmed", "destination_confirmed"))
CONFIRMATIONS = ("rights_confirmed", "contributors_confirmed", "destination_confirmed")
LIST_FIELDS = frozenset(("authors", "subjects", "file_names", "related_identifiers"))
MAX_INPUT = 65536


def _text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 16000


def prepare(provider, packet):
    """Check a bounded local packet without inferring permission or enabling submission."""
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise ValueError("Unsupported provider")
    if not isinstance(packet, dict) or not packet.keys() <= COMMON:
        raise ValueError("Unexpected field; do not provide tokens, credentials, or file contents")
    for key, val in packet.items():
        if key in CONFIRMATIONS:
            if type(val) is not bool:
                raise ValueError("Confirmations must be booleans explicitly supplied by the user")
        elif key in LIST_FIELDS:
            if not isinstance(val, list) or len(val) > 100 or not all(_text(item) for item in val):
                raise ValueError("Invalid list field")
        elif not _text(val):
            raise ValueError("Invalid text field")
    if "visibility" in packet and packet["visibility"] not in ("public", "embargoed", "restricted", "private"):
        raise ValueError("Select an explicit visibility")
    # File names are references, never paths or uploaded content.
    if any("/" in f or "\\" in f or f in (".", "..") or any(ord(c) < 32 for c in f)
           for f in packet.get("file_names", [])):
        raise ValueError("Supply file names only, not paths or contents")
    spec = PROVIDERS[provider]
    missing = [key for key in spec["required"] if not packet.get(key)]
    outstanding = [key for key in CONFIRMATIONS if packet.get(key) is not True]
    return {
        "provider": provider, "status": "local_preparation_only",
        "packet": packet, "missing_fields": missing, "review_required": outstanding,
        "metadata_ready_for_manual_review": not missing and not outstanding,
        "provider_validation": "not_performed", "provider_auth": "not_connected",
        "submitted": False, "published": False, "provider_record": None,
        "official_guide": spec["docs"], "provider_notes": list(spec["notes"]),
        "next_action": "Review locally; use the official provider workflow. No repository changes were made.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=tuple(PROVIDERS))
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        parser.error("Input exceeds safe size")
    try:
        result = prepare(args.provider, json.loads(raw))
    except (ValueError, TypeError, RecursionError, UnicodeError):
        parser.error("Invalid or unsupported local packet; no provider request was made")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
