"""Validate the guide-only Open Scholarship Finders directory edition, without network or regeneration.

The checked-in Markdown guides are canonical. Do not rebuild the retired routing catalogs from the
separate, unchanged marketplace edition. A directory version is maintained independently.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "plugins/open-scholarship-finders"
SCRIPTED = ROOT / "claude/open-scholarship-finders-scripts"
CONFIG = ROOT / "scripts/claude_bundle.json"
TEXT_LIMIT = 122740  # 25% of the refused 0.4.3 package's 490,960 text bytes; local policy.
ASSET = re.compile(r"\.(?:png|apng|jpe?g|gif|webp|avif|bmp|ico|icns|tiff?|heic|svgz?|woff2?|ttf|otf|ttc|eot)\b"
                   r"|data:(?:image|font)/|<(?:img|svg|picture)\b|!\[|@font-face", re.I)
SKILLS = frozenset("""check-data-and-code check-retractions check-reuse-rights compare-funders-and-disclosures
find-court-sources find-grants find-institute-data find-null-results find-replications find-research
find-slavery-records link-related-studies plan-research-handover prepare-archive-deposit preview-osf-edits
review-osf-study review-published-paper trace-us-funding translate-paper""".split())
FILES = frozenset({".claude-plugin/plugin.json", "LICENSE", "README.md", "PRIVACY.md",
                   *(f"skills/{name}/SKILL.md" for name in SKILLS),
                   "skills/find-research/references/source-examples.md",
                   "skills/trace-us-funding/references/funding-examples.md",
                   "skills/find-court-sources/references/court-examples.md"})
MANIFEST_FIELDS = {"name", "displayName", "version", "description", "author", "license", "repository",
                   "homepage", "keywords", "privacyPolicyUrl", "termsOfServiceUrl", "supportUrl", "documentationUrl"}


def problems(files):
    if sum(map(len, files.values())) > TEXT_LIMIT:
        yield "Text exceeds the directory edition budget."
    for name, data in files.items():
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name:
            yield f"Unsafe path: {name}"
        if path.suffix not in {".md", ".json"} and name != "LICENSE":
            yield f"{name} is not permitted text."
        if len(data) > 256 * 1024 or data.startswith(b"#!") or b"\0" in data:
            yield f"{name} is oversized or executable."
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            yield f"{name} is not UTF-8 text."
            continue
        if ASSET.search(text):
            yield f"{name} contains an image or font reference."
        if path.suffix == ".json":
            try:
                meta = json.loads(text)
            except ValueError:
                yield f"{name} is invalid JSON."
                continue
            if name == ".claude-plugin/plugin.json" and (not isinstance(meta, dict) or set(meta) - MANIFEST_FIELDS):
                yield "Manifest contains non-listing fields."
        if path.suffix == ".md":
            if re.search(r"(?im)^\s*(?:#!|import |from \w+ import |def |function |const )|\x60\x60\x60|\b(?:curl|wget|npx|pip)\s+\S+", text):
                yield f"{name} contains executable instructions."
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if not re.match(r"^(?:https?://|#|mailto:)", link):
                    target = path.parent / link.split("#")[0]
                    if ".." in target.parts or str(target) not in files:
                        yield f"{name} has an invalid local link."
            if re.search(r"(?i)ask the user to send the (?:list|address)|send (?:them|it) back|send Claude the address", text):
                yield f"{name} contains a blocked-address retry instruction."


def generate():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    files = {}
    for path in OUTPUT.rglob("*"):
        if path.is_symlink():
            raise SystemExit(f"Unexpected symlink: {path}")
        if path.is_file():
            if path.stat().st_mode & 0o111:
                raise SystemExit(f"Unexpected executable: {path}")
            files[path.relative_to(OUTPUT).as_posix()] = path.read_bytes()
    if set(files) != FILES:
        raise SystemExit(f"Unexpected/missing directory files: {sorted(set(files) ^ FILES)}")
    issues = list(problems(files))
    if issues:
        raise SystemExit("\n".join(issues))
    meta = json.loads(files[".claude-plugin/plugin.json"])
    if set(meta) != MANIFEST_FIELDS or meta["name"] != config["name"] or meta["version"] != config["directoryVersion"]:
        raise SystemExit("Directory manifest does not match directory version and identity.")
    for name in SKILLS:
        text = files[f"skills/{name}/SKILL.md"].decode()
        if not text.startswith(f"---\nname: {name}\ndescription: ") or "\n## Use cases\n" not in text or not re.search(r"\bUse (?:when|only|if|for|to|with|this)\b", text.splitlines()[2]):
            raise SystemExit(f"Missing skill identity or use cases: {name}")
        if len(text.splitlines()) > 500:
            raise SystemExit(f"Skill too long: {name}")
    return {OUTPUT / name: data for name, data in files.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the checked-in guides (no writes).")
    parser.parse_args()
    files = generate()
    print(f"Validated {len(files)} files, {sum(map(len, files.values()))} bytes; no network or writes.")
