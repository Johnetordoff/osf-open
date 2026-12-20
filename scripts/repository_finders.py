"""Generate local research repository catalog rows from the plugin manifests."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_FINDERS = ("harvard-dataverse", "figshare", "dryad", "zenodo", "pangaea", "mendeley-data")
DIRECTORY = "university-repositories"
FINDERS = (*EVIDENCE_FINDERS, DIRECTORY)


def repository_entries(claude=False):
    for provider in FINDERS:
        name = "finder-for-" + provider
        path = "./plugins/" + name
        root = ROOT / path
        meta = json.loads((root / "plugin.json").read_text())
        mirror = json.loads((root / ".claude-plugin/plugin.json").read_text())
        if meta["name"] != name or any(meta[k] != mirror[k] for k in ("name", "description", "version")):
            raise ValueError("Inconsistent plugin metadata for " + name)
        if claude:
            yield dict(name=name, source=path, description=meta["description"], version=meta["version"])
        else:
            yield dict(name=name, source=dict(source="local", path=path),
                       policy=dict(installation="AVAILABLE", authentication="ON_INSTALL"),
                       category="Scientific Research")
