"""Reproduce the Claude marketplace and directory from current reviewed source."""

import json

if __package__:
    from .build_master_plugin_index import product_titles
    from .claude_bundle import catalog_entries as claude_bundle_entries
    from .claude_ports import catalog_entries as claude_port_entries
    from .listing import claude_links
    from .repository_finders import catalog_entries, marketplace_main
    from .package import ROOT, claude_plugin, encode, read
    from .study_ledger import catalog_entry as study_ledger_entry
else:
    from build_master_plugin_index import product_titles
    from claude_bundle import catalog_entries as claude_bundle_entries
    from claude_ports import catalog_entries as claude_port_entries
    from listing import claude_links
    from repository_finders import catalog_entries, marketplace_main
    from package import ROOT, claude_plugin, encode, read
    from study_ledger import catalog_entry as study_ledger_entry

CATALOG = ROOT / ".claude-plugin/marketplace.json"
DIRECTORY = ROOT / "plugins/osf-open"


def generate():
    plugin = json.loads(read("plugin.json"))
    files = claude_plugin(plugin)

    version = plugin["version"]
    catalog = {
        "name": "osf-open-plugins",
        "owner": plugin["author"],
        "description": "Independent tools for public Open Science Framework research and research data repositories.",
        "plugins": [{
            "name": plugin["name"],
            "description": plugin["description"],
            "version": version,
            "source": "./" + DIRECTORY.relative_to(ROOT).as_posix(),
        }],
    }
    catalog["plugins"].extend(claude_bundle_entries())
    catalog["plugins"].append(study_ledger_entry())
    catalog["plugins"].extend(catalog_entries(claude=True))
    catalog["plugins"].extend(claude_port_entries())
    # Claude reads the entry before installation.
    titles = product_titles(catalog["plugins"])
    for entry in catalog["plugins"]:
        entry["displayName"] = titles[entry["name"]]
    # Label the direct checkout without changing the historical OSF Open ZIP builder.
    manifest = ".claude-plugin/plugin.json"
    files[manifest] = encode({**json.loads(files[manifest]), **claude_links(catalog["plugins"][0]["source"][2:]),
                              "displayName": titles[plugin["name"]]})
    return {CATALOG: encode(catalog), **{DIRECTORY / name: data for name, data in files.items()}}


def main():
    marketplace_main(__doc__, DIRECTORY, generate)


if __name__ == "__main__":
    main()
