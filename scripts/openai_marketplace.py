"""Generate and check the OpenAI catalog from current reviewed source."""

import json

if __package__:
    from .repository_finders import catalog_entries, local_entry, marketplace_main
    from .r1_repositories import branded, portable
    from . import r1_direct
    from .package import ROOT, encode, read, skill_files
else:
    from repository_finders import catalog_entries, local_entry, marketplace_main
    from r1_repositories import branded, portable
    import r1_direct
    from package import ROOT, encode, read, skill_files

CATALOG = ROOT / ".agents/plugins/marketplace.json"
PLUGIN = ROOT / "plugins/osf-open-chat"


def guide():
    """OSF Open's guide for Claude, with the steps for Codex."""
    text = read("claude/README.md").decode()
    for claude, codex in (
            ("claude plugin marketplace add", "codex plugin marketplace add"), ("claude plugin install", "codex plugin add"),
            ("It works in Claude chat, Cowork and Claude Code. It needs Python 3.12 or newer where Claude runs it, with",
             "It works in Codex. It needs Python 3.12 or newer, with"),
            ("Claude finds the record,", "The skill finds the record,"),
            ("In Claude chat and Cowork, the skill reads OSF with a small script. Allow `api.osf.io` under Settings > Capabilities "
             "first. In Claude Code, the four tools below start as well.",
             "It reads OSF with a small script that needs access to `api.osf.io`."),
            ("## Tools\n\n| Tool |", "## Lookups\n\n| Name |"),
            ("| Claude can't reach OSF | In Claude chat or Cowork, allow `api.osf.io` under Settings > Capabilities, then ask again. |",
             "| The script can't reach OSF | Allow access to `api.osf.io`, then ask again. |"),
            ("| The tools are missing | Run", "| Python is too old | Run")):
        if text.count(claude) != 1:
            raise SystemExit("claude/README.md has changed. Update guide() in openai_marketplace.py. It no longer says: " + claude)
        text = text.replace(claude, codex)
    return text.encode()


def generate():
    manifest = json.loads(read("plugin.json"))
    files = {
        PLUGIN / "plugin.json": encode(manifest),
        PLUGIN / "LICENSE": read("LICENSE"),
        PLUGIN / "README.md": guide(),
        **{PLUGIN / f"assets/{name}": read(f"assets/{name}") for name in ("icon.png", "icon-dark.png")},
        **{PLUGIN / path: data for path, data in skill_files().items()},
    }
    package_info = manifest["extensions"]["com.openai"]["interface"]
    catalog = {
        "name": "osf-open-plugins",
        "interface": {"displayName": "OSF Open Plugins"},
        "plugins": [
            local_entry(manifest["name"], "./" + PLUGIN.relative_to(ROOT).as_posix(), package_info["category"]),
            local_entry("study-ledger", "./plugins/study-ledger-codex"),
            *catalog_entries(),
            *(local_entry("finder-for-" + slug, "./plugins/r1-repositories/finder-for-" + slug) for slug in portable() if branded(slug)),
            *(local_entry(name, "./plugins/r1-direct/" + name) for name in r1_direct.names() if r1_direct.branded(name)),
        ],
    }
    files[CATALOG] = encode(catalog)
    return files


def main():
    marketplace_main(__doc__, PLUGIN, generate)


if __name__ == "__main__":
    main()
