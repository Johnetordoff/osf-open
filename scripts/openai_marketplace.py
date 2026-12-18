"""Generate and check the skills-only OpenAI catalog from the pinned ChatGPT release."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / ".agents/plugins/marketplace.json"
PLUGIN = ROOT / "plugins/osf-open-chat"
DIGEST = "a0c00e06d242eb2b0acb98f58df42b1e8bf0202f8b4270ebfb3cc60a3038335f"


def generate(archive):
    data = archive.read_bytes()
    if sha256(data).hexdigest() != DIGEST:
        raise SystemExit("The archive does not match the v0.3.0 ChatGPT release.")
    with ZipFile(BytesIO(data)) as package:
        files = {PLUGIN / path: package.read(path) for path in package.namelist()}
    manifest = json.loads(files[PLUGIN / 'plugin.json'])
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
    files[CATALOG] = (json.dumps(catalog, indent=2) + "\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", default=ROOT / "downloads/osf-open-chat.zip")
    parser.add_argument("--check", action="store_true", help="Verify files without writing them.")
    args = parser.parse_args()
    files = generate(args.archive)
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
