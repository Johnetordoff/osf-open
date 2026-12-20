"""Build private draft-preparation plugins from shared standard-library code."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from publisher_core import PROVIDERS

ROOT = Path(__file__).resolve().parent
OWL_SHA256 = "052928257b6d02b97af1711ab7a6f64dc9320c4adbbd5bf498d293649f81d93c"
VERSION = "0.1.1"
AUTHOR = {"name": "John Tordoff", "email": "john.e.tordoff@gmail.com"}
URL = "https://github.com/Johnetordoff/osf-open"
DETAILS = {
    "osf-preprints": ("Prepare a community preprint submission draft", "https://help.osf.io/article/691-preprint-moderation-policies"),
    "osf-registrations": ("Prepare a registration or preregistration draft", "https://help.osf.io/article/330-create-a-preregistration"),
    "harvard-dataverse": ("Prepare a dataset deposit draft", "https://guides.dataverse.org/en/latest/api/native-api.html"),
    "figshare": ("Prepare a Figshare research output draft", "https://docs.figshare.com/v2/"),
    "zenodo": ("Prepare a research output deposit draft", "https://developers.zenodo.org/"),
}


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def files(provider, owl):
    record = PROVIDERS[provider]
    name = "publisher-for-" + provider
    label = "Publisher for " + record["title"] + " (Draft Beta)"
    short, supplementary = DETAILS[provider]
    description = short + ". Local checklist and official handoff only; no live submission or account connection."
    interface = {
        "category": "Scientific Research", "displayName": label, "developerName": AUTHOR["name"],
        "defaultPrompt": "Help me prepare a draft for " + record["title"] + " without submitting anything.",
        "shortDescription": "Prepare publication drafts", "longDescription": description,
        "brandColor": "#175C43", "brandColorDark": "#BFC8CB",
        "logo": "./assets/icon.png", "logoDark": "./assets/icon.png",
        "composerIcon": "./assets/icon.png", "composerIconDark": "./assets/icon.png",
        "supportURL": URL + "/issues",
    }
    common = {"name": name, "version": VERSION, "description": description, "author": AUTHOR,
              "repository": URL, "license": "MIT", "keywords": ["research", "publisher", "draft", provider]}
    skill = f"""---
name: prepare-publication
description: {short}; check user-supplied metadata, permissions and official submission workflow without making any provider request.
---
# {label}

Independent Open Scholarship Framework integration. This is a **local draft-preparation beta**, not a connected repository account, native Publisher write tool, or published record.

1. Identify the specific repository destination, community or registry. State this plugin is not the provider or endorsed by it. Optionally accept a Study Ledger workspace reference explicitly supplied by the user, but do not connect an account or infer project access. Only the user's own or properly authorized materials may be prepared.
2. Ask for missing metadata only, using the user's chosen language. Preserve original titles, authors, scientific names, identifiers, units, source text and intended license. Do not invent authors, abstracts, methods, outcomes, contributor consent, rights, or a license. Ask for file names, never a credential or file path. Do not upload or send unpublished materials to any third party.
3. Check the following preliminary fields: {", ".join(record["required"])}. Confirm rights, contributor approval and exact destination separately; never set confirmations from model inference.
4. Where a trusted local Python runtime is available, offer the bundled standard-library script `scripts/publisher_core.py {provider}` with user-reviewed JSON on stdin. It checks a local packet and returns a missing-fields/review checklist. Do not execute arbitrary supplied code; do not write to disk unless the user directs it. If runtime unavailable, do the checklist in chat and clearly label it manual.
5. Return the draft packet, missing or unverified fields and next steps; distinguish local preparation from provider validation, submission and publication. All outputs remain **not submitted, not published**. This plugin has no write tools, no credentials, no automated browser submission, and no network API. Never treat approval to prepare as approval to deposit.
6. Check current authoritative submission rules before advising. Guide: {record["docs"]}. Supplementary policy: {supplementary}.
{"".join("   - "+note+chr(10) for note in record["notes"])}
7. Offer the official provider workflow for the author to review manually. Do not ask for secrets in chat, submit, claim a DOI, disclose private content, or count test traffic as users. If the user requests a real deposit, require a separately qualified authenticated Publisher integration and a review of the exact payload and destination.

The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework. It is independent of the Center for Open Science. [About](https://openscholarshipframework.org/about/). [Support]({URL}/issues).
"""
    return {
        "plugin.json": dump({"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
                             **common, "extensions": {"com.openai": {"interface": interface}}}),
        ".codex-plugin/plugin.json": dump({**common, "interface": {**interface, "capabilities": []}, "skills": "./skills"}),
        "skills/prepare-publication/SKILL.md": skill,
        "scripts/publisher_core.py": (ROOT / "publisher_core.py").read_text(),
        "README.md": f"# {label}\n\n{description}\n\nOfficial guide: {record['docs']}\n\n"
                     "The Finder is independent and stays read-only. This private beta has no network or mutation tool. "
                     "Study Ledger connection and combined full edition await authenticated workflow qualification.\n",
        "assets/icon.png": owl,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owl", type=Path, default=ROOT.parent / "marketing/finder-logos/master.png")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    owl = args.owl.read_bytes()
    if hashlib.sha256(owl).hexdigest() != OWL_SHA256:
        parser.error("Approved parent owl bytes do not match")
    args.out.mkdir(parents=True, exist_ok=True)
    for provider in PROVIDERS:
        target = args.out / f"publisher-for-{provider}-{VERSION}.zip"
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path, data in sorted(files(provider, owl).items()):
                item = zipfile.ZipInfo(path, date_time=(2026, 12, 20, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(item, data)
        print(target)


if __name__ == "__main__":
    main()
