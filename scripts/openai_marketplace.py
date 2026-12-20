"""Generate and check the OpenAI catalog from current reviewed source."""

import argparse
import json

if __package__:
    from .repository_finders import repository_entries
    from .package import ROOT, encode, read, skill_files
else:
    from repository_finders import repository_entries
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
        "plugins": [{
            "name": manifest["name"],
            "source": {"source": "local", "path": "./" + PLUGIN.relative_to(ROOT).as_posix()},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": package_info["category"],
        }],
    }
    catalog["plugins"].append({
        "name": "study-ledger",
        "source": {"source": "local", "path": "./study-ledger"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Scientific Research",
    })
    catalog["plugins"].extend(repository_entries())
    files[CATALOG] = encode(catalog)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify files without writing them.")
    args = parser.parse_args()
    files = generate()
    for path in PLUGIN.rglob("*"):
        if path.is_symlink() or (path.is_file() and path not in files and "__pycache__" not in path.parts):
            raise SystemExit(f"Unexpected plugin file. Review {path.relative_to(ROOT)}.")
    for path, content in files.items():
        if path.is_file() and path.read_bytes() == content:
            continue
        if args.check:
            raise SystemExit(f"Out of date: {path.relative_to(ROOT)}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


if __name__ == "__main__":
    main()
