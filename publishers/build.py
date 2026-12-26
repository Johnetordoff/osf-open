"""Build private draft-preparation plugins from shared standard-library code."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from publisher_core import PROVIDERS

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "scripts"))
from listing import REPO as URL, guide, openai_links  # noqa: E402

OWL_SHA256 = "5ac9d67146e3a5ef302b7185bb31048b58d65bc911e8bdf0dba0c2476d5ea0e0"  # The approved owl, master.png, at the size of a listing icon.
VERSION = "0.1.2"
AUTHOR = {"name": "John Tordoff"}
DETAILS = {
    "osf-preprints": ("Prepare a community preprint submission draft", "https://help.osf.io/article/691-preprint-moderation-policies"),
    "osf-registrations": ("Prepare a registration or preregistration draft", "https://help.osf.io/article/330-create-a-preregistration"),
    "harvard-dataverse": ("Prepare a dataset deposit draft", "https://guides.dataverse.org/en/latest/api/native-api.html"),
    "figshare": ("Prepare a Figshare research output draft", "https://docs.figshare.com/v2/"),
    "zenodo": ("Prepare a research output deposit draft", "https://developers.zenodo.org/"),
}


# What a depositor may see, and what to do about it.
ROWS = (
    ("The script does not start", "Run `python3 --version`. It needs Python 3.12 or newer. Without it, ask for the checklist in the chat."),
    ("“Unexpected field”", "Take out anything that is not in the list of fields. Never add a token, a password or a file's contents."),
    ("“Supply file names only”", "Give the name of each file without its folder."),
    ("A field is listed as missing", "Add it, or say that it does not apply. The plugin never fills it in for you."),
    ("The repository refuses the deposit", "Read its message and its current guide. This plugin can't see your account there."))


def readme(label, description, name, title, record):
    fields = ", ".join(f.replace("_", " ") for f in record["required"])
    how = (f"1. Say what you want to deposit. Claude or ChatGPT asks only for details that are missing: {fields}.\n"
           "2. Confirm that you hold the rights, that every contributor agrees and that this is the right destination. The plugin "
           "never assumes a yes.\n"
           "3. You get a checked draft and a list of what is still open.\n"
           f"4. You submit it yourself on {title}, following its [official guide]({record['docs']}).")
    limits = ("- It prepares a draft. It never signs in, uploads, submits or publishes.\n"
              f"- A complete checklist does not mean that {title} accepts the work.\n"
              + "".join(f"- {note}\n" for note in record["notes"])
              + f"- {title} does not run or endorse this plugin.")
    setup = ("This is a private beta, so it is in no marketplace yet. Unzip the package and add the folder as a plugin in an app that "
             "reads `plugin.json`, such as Codex. The check is one Python script. It needs Python 3.12 or newer and works offline.")
    return guide(label, description, name, setup, [
        f"Help me prepare a draft for {title} without submitting anything.",
        f"Which details does {title} need before I can deposit my work?",
        "Check this draft and list what is missing or not confirmed yet."],
        (("How it works", how), ("Limits", limits)), ROWS,
        "Your draft stays in the chat and on your computer. The plugin sends nothing to the repository or to its author. What you type "
        "in a chat is also handled by your AI app.", commands="", warning="Never paste a password, a token or a private link.")


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def files(provider, owl):
    record = PROVIDERS[provider]
    name = "publisher-for-" + provider
    label = "Publisher for " + record["title"] + " (Draft Beta)"
    short, supplementary = DETAILS[provider]
    description = short + ". Local checklist and official handoff only; no live submission or account connection."
    links = openai_links("publishers")
    about = (f"{description} You get a list of what {record['title']} needs, a checked draft and what is still open. You then submit it "
             "yourself. The plugin never signs in, uploads or publishes, and it is independent of the repository.")
    interface = {
        "category": "Scientific Research", "displayName": label, "developerName": AUTHOR["name"],
        "defaultPrompt": ["Help me prepare a draft for " + record["title"] + " without submitting anything.",
                          "Which details does " + record["title"] + " need before I can deposit my work?",
                          "Check this draft and list what is missing or not confirmed yet."],
        "shortDescription": "Prepare publication drafts", "longDescription": about,
        "brandColor": "#175C43", "brandColorDark": "#BFC8CB",
        "logo": "./assets/icon.png", "logoDark": "./assets/icon.png",
        "composerIcon": "./assets/icon.png", "composerIconDark": "./assets/icon.png",
        **links,
    }
    common = {"name": name, "version": VERSION, "description": description, "author": AUTHOR,
              "repository": URL, "license": "MIT", "keywords": ["research", "publisher", "draft", provider]}
    skill = f"""---
name: prepare-publication
description: Use when the user wants to deposit or submit their own work to {record["title"]}. {short}, check the details, permissions and official workflow, and never contact the repository.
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
        "scripts/publisher_core.py": (ROOT / "publisher_core.py").read_text(encoding="utf-8"),
        "README.md": readme(label, description, name, record["title"], record),
        "LICENSE": (ROOT.parent / "LICENSE").read_text(encoding="utf-8"),
        "assets/icon.png": owl,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owl", type=Path, default=ROOT.parent / "marketing/finder-logos/owl-512.png")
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
