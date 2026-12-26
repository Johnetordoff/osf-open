"""Reproduce the Claude marketplace and directory from current reviewed source."""

import hashlib
import json
from zipfile import ZipFile

if __package__:
    from .build_master_plugin_index import product_titles
    from .claude_bundle import catalog_entries as claude_bundle_entries
    from .claude_ports import catalog_entries as claude_port_entries
    from .listing import claude_links
    from .repository_finders import catalog_entries, marketplace_main
    from .package import ROOT, claude_plugin, encode, read
else:
    from build_master_plugin_index import product_titles
    from claude_bundle import catalog_entries as claude_bundle_entries
    from claude_ports import catalog_entries as claude_port_entries
    from listing import claude_links
    from repository_finders import catalog_entries, marketplace_main
    from package import ROOT, claude_plugin, encode, read

CATALOG = ROOT / ".claude-plugin/marketplace.json"
DIRECTORY = ROOT / "plugins/osf-open"


def study_ledger_source(repo):
    # The public catalog uses the identical ZIP as a direct Claude upload.
    revision = "3f9e3a454bce7344b6df91e92a542cacad68f00c"
    archive = ROOT / "study-ledger/downloads/0.3.2/study-ledger-claude-code.zip"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != "4db3d817d549a84769db97977bf0f9bfa7f3b76fd610a7e10c5942c05502662d":
        raise SystemExit("Publish the new Claude archive and pin its revision and hash.")
    mirror = ROOT / "plugins/study-ledger-claude"
    with ZipFile(archive) as package:
        paths = {p.relative_to(mirror).as_posix() for p in mirror.rglob("*") if p.is_file()}
        if sorted(paths) != sorted(package.namelist()) or any(
            package.read(name) != (mirror / name).read_bytes() for name in paths
        ):
            raise SystemExit("Study Ledger plugin source and ZIP differ.")
        manifest = json.loads(package.read(".claude-plugin/plugin.json"))
    return {
        "name": manifest["name"], "version": manifest["version"],
        "description": manifest["description"],
        "source": {
            "source": "archive",
            "url": f"https://raw.githubusercontent.com/{repo}/{revision}/study-ledger/downloads/0.3.2/{archive.name}",
            "sha256": digest,
        },
    }


def generate():
    plugin = json.loads(read("plugin.json"))
    files = claude_plugin(plugin)

    repo = plugin["repository"].removeprefix("https://github.com/")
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
    catalog["plugins"].append(study_ledger_source(repo))
    catalog["plugins"].extend(catalog_entries(claude=True))
    catalog["plugins"].extend(claude_port_entries())
    # Claude reads the entry before installation, even for archived plugins.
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
