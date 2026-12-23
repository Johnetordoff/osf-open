"""Keep each Finder independently installable with deterministic, byte-identical modules."""
import argparse

from repository_finders import EVIDENCE_FINDERS, ROOT

SOURCE = ROOT / "scripts" / "finders"


def modules(provider):
    if provider == "zenodo":  # Python standard-library runtime.py; no shared JavaScript modules.
        return
    yield "runtime.mjs"
    yield "evidence.mjs"
    if provider != "zenodo":
        yield "repository.mjs"
    if provider in ("pangaea", "mendeley-data"):
        yield "datacite.mjs"


def sync(*, check):
    stale = []
    for provider in EVIDENCE_FINDERS:
        folder = ROOT / "plugins" / ("finder-for-" + provider) / "scripts"
        for name in modules(provider):
            source = (SOURCE / name).read_bytes()
            target = folder / name
            if target.is_symlink() or not target.resolve().is_relative_to(folder.resolve()):
                raise ValueError("Expected a portable module in " + str(folder))
            if target.is_file() and target.read_bytes() == source:
                continue
            if check:
                stale.append(str(target.relative_to(ROOT)))
            else:
                target.write_bytes(source)
    if stale:
        raise SystemExit("Run python3 -B scripts/sync_finders.py to update " + ", ".join(stale))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing")
    sync(check=parser.parse_args().check)
