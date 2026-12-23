"""Shared catalog entries and offline marketplace verification."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_FINDERS = ("harvard-dataverse", "figshare", "dryad", "zenodo", "pangaea", "mendeley-data")
DIRECTORY = "university-repositories"
FINDERS = (*EVIDENCE_FINDERS, DIRECTORY)
# Hosted Finders packaged for Claude only. They have no portable plugin.json.
CLAUDE_HOSTED = ("r1-universities",)


def local_entry(name, path, category="Scientific Research"):
    return dict(name=name, source=dict(source="local", path=path),
                policy=dict(installation="AVAILABLE", authentication="ON_INSTALL"), category=category)


def _metadata(name, path, claude_path):
    meta = json.loads((ROOT / path / "plugin.json").read_text())
    mirror = json.loads((ROOT / claude_path / ".claude-plugin/plugin.json").read_text())
    if meta["name"] != name or any(meta[k] != mirror[k] for k in ("name", "description", "version")):
        raise ValueError("Inconsistent plugin metadata for " + name)
    return meta


def repository_entries(claude=False):
    for provider in FINDERS:
        name = "finder-for-" + provider
        path = "./plugins/" + name
        meta = _metadata(name, path, path)
        if claude:
            yield dict(name=name, source=path, description=meta["description"], version=meta["version"])
        else:
            yield local_entry(name, path)


def hosted_entries():
    for provider in CLAUDE_HOSTED:
        name = "finder-for-" + provider
        path = "./plugins/" + name
        meta = json.loads((ROOT / path / ".claude-plugin/plugin.json").read_text())
        if meta["name"] != name:
            raise ValueError("Inconsistent plugin metadata for " + name)
        yield dict(name=name, source=path, description=meta["description"], version=meta["version"])


def catalog_entries(claude=False):
    # Review ships separately from the pinned Study Ledger archive.
    name = "study-ledger-review"
    path = "./plugins/study-ledger-review-codex"
    claude_path = "./plugins/study-ledger-review-claude-code"
    meta = _metadata(name, path, claude_path)
    if claude:
        yield dict(name=name, description="Compare study outcomes, sample sizes and analysis plans. "
                   "Check dataset citations and export a single review or a batch.",
                   version=meta["version"], source=claude_path)
    else:
        yield local_entry(name, path)
    yield from repository_entries(claude)
    if claude:
        yield from hosted_entries()


def marketplace_main(description, directory, generate):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--check", action="store_true", help="Check generated files without writing.")
    args = parser.parse_args()
    files = generate()
    # Check every destination before writing, including the catalog outside the plugin.
    for path in files:
        if path.resolve() != path:
            raise SystemExit(f"Unexpected marketplace symlink: {path.relative_to(ROOT)}")
    for path in directory.rglob("*"):
        if path.is_symlink() or (path.is_file() and path not in files and "__pycache__" not in path.parts):
            raise SystemExit(f"Unexpected plugin file. Review {path.relative_to(ROOT)} before regenerating.")
    for path, data in files.items():
        if path.is_file() and path.read_bytes() == data:
            continue
        if args.check:
            raise SystemExit(f"Stale {path.relative_to(ROOT)}. Run python3 scripts/{parser.prog}.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
