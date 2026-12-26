"""Package the hosted single-campus R1 Finders as Claude plugins.

Skills come unchanged from the hosted packages: NNN.zip files in a local folder, as downloaded from
https://r1-research-finder.johnetordoff.chatgpt.site/campus/NNN/plugin.zip
Guides, licenses and manifests are written here, so they need no download. Icons come from claude_icons.py.
"""
import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from .listing import HOSTED, HOSTED_ROWS, REPO, claude_links, guide, table
else:
    from listing import HOSTED, HOSTED_ROWS, REPO, claude_links, guide, table

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "plugins/r1-campuses"
TITLES = json.loads((ROOT / "plugin-index/titles.json").read_text(encoding="utf-8"))
CASES = ROOT / "analytics/finder_cases/campus.json"
VERSION = "1.0.1"  # Raise it with every change to a guide, a manifest or a skill.
SITE = "https://r1-research-finder.johnetordoff.chatgpt.site"
KEYS = [f"{n:03}" for n in range(1, 188)]
SKILLS = ("open-scholarship-scientific-translation", "r1-campus-research")
MEMBERS = {"assets/owl.png", "mcp.json", "plugin.json", *(f"skills/{s}/SKILL.md" for s in SKILLS)}


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def convert(archive, key):
    """Return the plugin name and its skills and settings, or raise if the package is not as expected."""
    with ZipFile(archive) as package:
        if sorted(package.namelist()) != sorted(MEMBERS):
            raise ValueError(f"{key}: unexpected files")
        if any(package.getinfo(m).file_size > 1_000_000 for m in MEMBERS):
            raise ValueError(f"{key}: oversized file")
        source = json.loads(package.read("plugin.json"))
        servers = json.loads(package.read("mcp.json"))["mcpServers"]
        files = {f"skills/{s}/SKILL.md": package.read(f"skills/{s}/SKILL.md") for s in SKILLS}
    name, server, url = source["name"], "r1-" + key, f"{SITE}/campus/{key}/mcp"
    if not re.fullmatch(r"(finder-for-r1|r1-affiliation)-[a-z0-9-]{1,40}", name):
        raise ValueError(f"{key}: unexpected name")
    if list(servers) != [server] or servers[server]["url"] != url:
        raise ValueError(f"{key}: wrong server")
    if f"directory entry {key} ".encode() not in files["skills/r1-campus-research/SKILL.md"]:
        raise ValueError(f"{key}: skill is for another campus")
    files[".claude-plugin/plugin.json"] = encode({k: source[k] for k in ("name", "description", "author", "keywords")})
    files[".mcp.json"] = encode({"mcpServers": {server: {"type": "http", "url": url}}})
    return name, files


def readme(title, meta, case):
    school, doi = title.removeprefix("Finder for "), case["id"].removeprefix("dc:")
    tools = table(("Tool", "What it does"), (
        ("`r1_search`", f"Searches public records that list {school} as an author's or contributor's affiliation"),
        ("`r1_record`", "Checks one record by its exact ID and can prepare it for translation"),
        ("`r1_campuses`", "Shows the university and the ROR ID that this plugin is fixed to")))
    limits = (f"- A match shows that DataCite links an author or contributor to {school}. It does not show that the work is in "
              "the university's own repository, is peer reviewed or is free to read.\n"
              "- Many records name no university ID, so a short list does not mean that there is little research.\n"
              "- The university does not run or endorse this plugin.")
    prompts = [f"Find {school} research on “{case['args']['query']}”. Show the affiliation evidence for each result.",
               f"Check DOI {doi} and cite it if it lists {school}.",
               f"Translate the title of DOI {doi} into Spanish. Keep the original beside it."]
    return guide(title, meta["description"], meta["name"], HOSTED, prompts, (("Tools", tools), ("Limits", limits)),
                 HOSTED_ROWS, "Your search words and record IDs go to the hosted service and to DataCite. The service may count "
                 "calls and failures.").encode()


def generate():
    """The guide, license and manifest of every campus plugin."""
    cases = {case.get("campus"): case for case in json.loads(CASES.read_text(encoding="utf-8"))}
    files = {}
    for path in sorted(OUTPUT.glob("*/.mcp.json")):
        folder = path.parent
        (server, _), = json.loads(path.read_text(encoding="utf-8"))["mcpServers"].items()
        key = server.removeprefix("r1-")
        old = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        meta = {"name": folder.name, "version": VERSION, "description": old["description"], "author": old["author"],
                "license": "MIT", "repository": REPO,
                **claude_links("plugins/r1-campuses/" + folder.name, f"{SITE}/campus/{key}"),
                "keywords": old["keywords"], "displayName": TITLES[folder.name]}
        files |= {folder / ".claude-plugin/plugin.json": encode(meta), folder / "LICENSE": (ROOT / "LICENSE").read_bytes(),
                  folder / "README.md": readme(TITLES[folder.name], meta, cases[key])}
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path, nargs="?",
                        help="Folder containing 001.zip through 187.zip. Leave it out to keep the current skills.")
    parser.add_argument("--check", action="store_true", help="Report drift without writing")
    args = parser.parse_args()
    if args.downloads:
        # Validate the whole roster before writing anything.
        plugins = dict(convert(args.downloads / f"{key}.zip", key) for key in KEYS)
        if len(plugins) != len(KEYS):
            raise SystemExit("Two campuses share a plugin name.")
        for name, files in plugins.items():
            for path, data in files.items():
                target = OUTPUT / name / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
    for path, data in generate().items():
        if path.is_file() and path.read_bytes() == data:
            continue
        if args.check:
            raise SystemExit(f"Stale {path.relative_to(ROOT)}. Run python3 scripts/r1_campuses.py.")
        path.write_bytes(data)


if __name__ == "__main__":
    main()
