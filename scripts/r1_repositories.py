"""Package live-checked R1 repository Finders for Claude from the university builder."""
import argparse
import csv
import gzip
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "plugins/r1-repositories"
sys.path.insert(0, str(ROOT / "university"))
from build import build, profiles  # noqa: E402

# Each returned a public record and confirmed it by exact lookup on 23 December 2026.
QUALIFIED = ("caltechdata", "columbia-academic-commons", "harvard-dash", "mit-dspace", "nyu-ultraviolet",
             "penn-scholarlycommons", "penn-state-scholarsphere", "stanford-digital-repository",
             "temple-scholarshare")
# Campuses whose own repository had no Finder yet. The term is the search that was checked live.
COMPLETED = ROOT / "university/r1_profiles.tsv"
FOLDERS = (".claude-plugin", "data", "scripts", "skills")
# The server reads its identity from plugin.json. Only the ChatGPT listing uses its artwork paths.
FILES = (".mcp.json", "LICENSE", "README.md", "plugin.json")


def completed():
    with COMPLETED.open(encoding="utf-8", newline="") as source:
        return [dict(row, slug="finder-for-" + row["slug"], scope="University likely", route="OpenAlex")
                for row in csv.DictReader(source, delimiter="\t")]


def slugs():
    return [*QUALIFIED, *(row["slug"].removeprefix("finder-for-") for row in completed())]


def generate():
    rows = {row["slug"]: row for row in [*profiles(), *completed()]}
    files = {}
    with TemporaryDirectory() as tmp:
        for slug in slugs():
            name = "finder-for-" + slug
            build(Path(tmp), rows[name])
            source = Path(tmp) / name
            paths = [source / f for f in FILES]
            paths += [p for folder in FOLDERS for p in (source / folder).rglob("*") if p.is_file()]
            files.update({Path(name) / p.relative_to(source): p.read_bytes() for p in paths})
    return files


def content(path, data):
    # Compressed bytes can differ between zlib versions.
    return gzip.decompress(data) if path.suffix == ".gz" else data


def stale():
    files = generate()
    found = {p.relative_to(OUTPUT) for p in OUTPUT.glob("*/**/*") if p.is_file() and p.name != "icon.png"}
    return sorted(str(p) for p in found ^ files.keys()) + sorted(
        str(p) for p in found & files.keys()
        if content(p, files[p]) != content(p, (OUTPUT / p).read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check generated files without writing.")
    if parser.parse_args().check:
        if changed := stale():
            raise SystemExit("Stale R1 repository Finders: " + ", ".join(changed))
        return
    for path, data in generate().items():
        target = OUTPUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or content(path, target.read_bytes()) != content(path, data):
            target.write_bytes(data)


if __name__ == "__main__":
    main()
