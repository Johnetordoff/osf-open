"""Convert the hosted single-campus R1 Finder packages into Claude plugins.

Read NNN.zip files from a local folder, as downloaded from
https://r1-research-finder.johnetordoff.chatgpt.site/campus/NNN/plugin.zip
Skills are copied unchanged. Icons come from claude_icons.py instead of the shared artwork.
"""
import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile

from claude_ports import gateway_url

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "plugins/r1-campuses"
SITE = "https://r1-research-finder.johnetordoff.chatgpt.site"
KEYS = [f"{n:03}" for n in range(1, 188)]
SKILLS = ("open-scholarship-scientific-translation", "r1-campus-research")
MEMBERS = {"assets/owl.png", "mcp.json", "plugin.json", *(f"skills/{s}/SKILL.md" for s in SKILLS)}


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def convert(archive, key):
    """Return the plugin name and its files, or raise if the package is not as expected."""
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
    files[".claude-plugin/plugin.json"] = encode({
        **{k: source[k] for k in ("name", "version", "description", "author")},
        "homepage": f"{SITE}/campus/{key}",
        "repository": "https://github.com/Johnetordoff/osf-open",
        "privacyPolicyUrl": "https://github.com/Johnetordoff/osf-open/blob/main/docs/finders/PRIVACY.md",
        "license": "MIT",
        "keywords": source["keywords"],
    })
    # Claude installs default to this plugin's measured route; the gateway forwards to url.
    files[".mcp.json"] = encode({"mcpServers": {server: {"type": "http", "url": gateway_url(name)}}})
    return name, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path, help="Folder containing 001.zip through 187.zip")
    args = parser.parse_args()
    # Validate the whole roster before writing anything.
    plugins = dict(convert(args.downloads / f"{key}.zip", key) for key in KEYS)
    if len(plugins) != len(KEYS):
        raise SystemExit("Two campuses share a plugin name.")
    for name, files in plugins.items():
        for path, data in files.items():
            target = OUTPUT / name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    print(f"Wrote {len(plugins)} plugins. Run python3 scripts/marketplace.py next.")


if __name__ == "__main__":
    main()
