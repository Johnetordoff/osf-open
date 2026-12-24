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


def generate():
    manifest = json.loads(read("plugin.json"))
    files = {
        PLUGIN / "plugin.json": encode(manifest),
        PLUGIN / "LICENSE": read("LICENSE"),
        **{PLUGIN / f"assets/{name}": read(f"assets/{name}") for name in ("icon.png", "icon-dark.png")},
        **{PLUGIN / path: data for path, data in skill_files().items()},
    }
    package_info = manifest["extensions"]["com.openai"]["interface"]
    catalog = {
        "name": "osf-open-plugins",
        "interface": {"displayName": "OSF Open Plugins"},
        "plugins": [
            local_entry(manifest["name"], "./" + PLUGIN.relative_to(ROOT).as_posix(), package_info["category"]),
            local_entry("study-ledger", "./study-ledger"),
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
