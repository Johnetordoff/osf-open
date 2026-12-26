"""Build Open Scholarship Finders, one Claude plugin that does the work of all the single ones.

It ships skills and no server: a local server does not run in Claude chat, and 344 plugins would load too
many tools. The code and data are copies. Edit them where they are maintained, edit claude_bundle.json, then
run this script and scripts/marketplace.py. The files in WRITTEN are edited in the plugin itself.

This is the edition in the GitHub marketplace. Anthropic's directory takes no scripts from a personal account, so
scripts/claude_directory_plugin.py builds a second edition for it, in plugins/open-scholarship-finders.
"""
import gzip
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from repository_finders import marketplace_main  # noqa: E402

# University Finders have a build module of the same name, so this one is not imported.
CAMPUSES = runpy.run_path(str(ROOT / "r1/build.py"))["campuses"]
CONFIG = ROOT / "scripts/claude_bundle.json"
OUTPUT = ROOT / "claude/open-scholarship-finders-scripts"
RESEARCH = "skills/find-research/"
OSF = "skills/review-osf-study/"
FUNDING = "skills/trace-us-funding/"
REPO = "https://github.com/Johnetordoff/osf-open"
# Anthropic's directory holds a plugin for review when a text file passes 256 KiB.
MAXIMUM = 240_000
WRITTEN = (".claude-plugin/icon.png", "README.md", RESEARCH + "SKILL.md", RESEARCH + "scripts/find.py",
           RESEARCH + "scripts/bundle_text.py",
           *(f"{RESEARCH}scripts/finders/{name}.py" for name in (
               "arxiv", "genie", "gnomad", "open_data", "specimens", "us_research")),
           "skills/find-institute-data/SKILL.md", OSF + "SKILL.md", "skills/translate-paper/SKILL.md",
           "skills/translate-paper/scripts/paper.py", FUNDING + "SKILL.md", FUNDING + "scripts/funding.py", FUNDING + "scripts/web.py",
           *(f"{FUNDING}data/{name}.json" for name in ("agencies", "portals", "repositories")))
MODULES = ("finder_core.py", "finder_text.py", "affiliation.py", "clinicaltrials.py", "lookup.py")
FINDERS = {name.replace("-", "_"): ROOT / f"plugins/finder-for-{name}/runtime.py" for name in (
    "figshare", "dryad", "harvard-dataverse", "mendeley-data", "pangaea", "zenodo", "internet-archive",
    "chop-dataverse", "gsk", "monell", "msk-cbioportal", "regeneron", "uc-berkeley-research-data", "wistar")}
FINDERS |= {name.replace("-", "_"): ROOT / f"plugins/claude/finder-for-{name}/runtime.py" for name in (
    "yale-dataverse", "ucla-dataverse", "northwestern-prism")}
FINDERS["agencies"] = ROOT / "addons/science-finders/finder.py"
DIRECTORY = ROOT / "plugins/finder-for-university-repositories"
COLUMNS = ("id", "name", "institution", "country", "url", "aliases", "registries", "scope", "route", "slug")
# The directory Finder reads one compressed file. The plugin holds plain text in parts instead.
LOADER = re.compile(r"META = json\.loads\(.*?(?=SOURCES = \{r\[)", re.S)
PARTS = '''META = %s
ROWS = [dict(zip(%s, row)) for part in sorted((HERE.parents[1] / "data").glob("repositories-*.json"))
        for row in json.loads(part.read_text(encoding="utf-8"))]
for row in ROWS:
    row["registries"] = row["registries"].split()
'''


# The single skills suggest Study Ledger, an app of its own. This plugin gives its results in the conversation.
WORDING = (("Offer a copyable summary for Study Ledger.", "Offer a summary that the user can copy."),
           ("Optionally provide a short note to copy into Study Ledger.", "Offer a short note that the user can copy."),
           ("A user may copy the report into Study Ledger.", "The user may copy the report."),
           ("It is suitable for manual transfer to Study Ledger; no live Study Ledger integration or write is present.",
            "Nothing is sent anywhere."),
           (" Transfer selected public evidence manually to Study Ledger if desired.", ""),
           (" This optional Finder does not automatically connect to Study Ledger.", ""),
           ("| Carry findings into Study Ledger |", "| Keep the findings |"))


def load():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def lines(rows):
    """One compact JSON value per line, so that a change to one row shows as one line."""
    return ("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n").encode()


def singles():
    """The reviewed directory row of each single-repository plugin, by plugin name."""
    folders = [*(ROOT / "plugins/r1-repositories").glob("*/data"), *(ROOT / "plugins/claude").glob("*/data")]
    found = {}
    for folder in sorted(folders):
        plain = folder / "sources.json"
        text = plain.read_bytes() if plain.is_file() else gzip.decompress((folder / "sources.json.gz").read_bytes())
        found[folder.parent.name], = json.loads(text)
    return found


def repositories():
    """Every directory row, with the reviewed names of the repositories that have their own plugin."""
    rows = {r["id"]: r for r in json.loads(gzip.decompress((DIRECTORY / "data/sources.json.gz").read_bytes()))}
    reviewed = {r["id"]: r for r in singles().values()}
    # LibraData is listed with its own server and with DataCite. Its plugin uses DataCite.
    rows = {k: r for k, r in rows.items() if r["route"] != "Dataverse"}
    for key, row in reviewed.items():
        kept = {k: v for k, v in row.items() if k in COLUMNS}
        rows[key] = {**dict.fromkeys(COLUMNS, ""), "registries": [], **rows.get(key, {}), **kept}
    return [[" ".join(r[c]) if c == "registries" else r[c] for c in COLUMNS] for r in rows.values()]


def split(rows):
    """Text files that stay under the size limit."""
    parts, size = [[]], 0
    for row in rows:
        length = len(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()) + 2
        if size + length > MAXIMUM:
            parts.append([])
            size = 0
        parts[-1].append(row)
        size += length
    return {f"repositories-{n:02}.json": lines(part) for n, part in enumerate(parts, 1)}


def changed(path, *pairs):
    """A copied script with parts replaced that this plugin does not use. Stops if the source no longer has them."""
    text = (ROOT / path).read_text(encoding="utf-8")
    for before, after in pairs:
        if text.count(before) != 1:
            raise SystemExit(f"{path} has changed. Update claude_bundle.py. It no longer says: {before}")
        text = text.replace(before, after)
    return text.encode()


def osf_tools():
    """Study Ledger's tools without its local web server, which this plugin never starts."""
    text = changed("study-ledger/server.py", ("import argparse\n", ""), ("import sys\n", ""),
                   ("from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n", ""),
                   ('"""Read-only OSF tools for MCP clients. Run with --http for a loopback test endpoint."""',
                    '"""Read-only OSF tools. The script osf.py calls them."""')).decode()
    kept, found, _ = text.partition("\n\nclass LocalHandler(")
    if not found:
        raise SystemExit("study-ledger/server.py has changed. Update osf_tools in claude_bundle.py.")
    return (kept.rstrip() + "\n").encode()


def directory_finder():
    """The directory Finder, reading the parts and returning up to ten records instead of three."""
    meta = json.loads((DIRECTORY / "plugin.json").read_text(encoding="utf-8"))
    meta = dict(name=meta["name"], version=meta["version"], extensions={"com.openai": {"interface": {
        "displayName": meta["extensions"]["com.openai"]["interface"]["displayName"]}}})
    source, changed = LOADER.subn(lambda _: PARTS % (meta, COLUMNS), (DIRECTORY / "runtime.py").read_text(encoding="utf-8"))
    for before in ('"maximum": 3, "default": 3}', "1 <= limit <= 3 "):
        changed += source.count(before)
        source = source.replace(before, before.replace("maximum\": 3", "maximum\": 10").replace("<= 3", "<= 10"))
    # LibraData is searched through DataCite here, so nothing asks its own server.
    for before in (',\n           "Dataverse": ("https://dataverse.lib.virginia.edu", "/api/")',):
        changed += source.count(before)
        source = source.replace(before, "")
    if changed != 5:
        raise SystemExit("The directory Finder has changed. Update directory_finder in claude_bundle.py.")
    return source.encode()


def skill(item):
    """The files of one skill, under its name in this plugin."""
    source = ROOT / item["from"]
    old, new = source.name, item["name"]
    for path in sorted(source.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        name, data = path.relative_to(source).as_posix(), path.read_bytes()
        if path.suffix == ".md":
            text = data.decode()
            if name == "SKILL.md":
                head = f"---\nname: {new}\ndescription: {json.dumps(item['description'], ensure_ascii=False)}\n---\n"
                text = head + text.split("\n---\n", 1)[1]
            else:  # The version is the single plugin's.
                text = re.sub(r"Beta [0-9.]+ · | · Beta [0-9.]+| · [0-9]+\.[0-9]+\.[0-9]+(?=\n)", "", text)
                text = text.replace(f"the {old} directory", f"the {new} directory")
            for before, after in WORDING:
                text = text.replace(before, after)
            if name.endswith("six-languages.md"):
                text = "".join(line for line in text.splitlines(True) if "Study Ledger" not in line)
            for before, after in item.get("replace", ()):
                if name == "SKILL.md" and text.count(before) != 1:
                    raise SystemExit(f"{item['from']} no longer says: {before}")
                text = text.replace(before, after)
            data = text.encode()
        elif len(data) > MAXIMUM:
            data = lines(json.loads(data))
        yield f"skills/{new}/{name}", data


def hosts(config):
    """Every site the scripts contact. The README lists them."""
    named = {s["host"] for s in config["sources"] if "host" in s}
    checks = {h for item in config["skills"]
              for h in json.loads((ROOT / item["from"]).parents[1].joinpath(".claude-plugin/plugin.json").read_text())
              .get("network", {}).get("hosts", ())}
    return sorted(named | checks | {"api.openalex.org", "api.openaire.eu", "api.datacite.org", "api.osf.io",
                                   "pmc-oa-opendata.s3.amazonaws.com"})


def manifest(config):
    page = f"{REPO}/tree/main/{OUTPUT.relative_to(ROOT).as_posix()}"
    return dict({k: config[k] for k in ("name", "displayName", "version", "description")},
                author={"name": "John Tordoff"}, license="MIT", repository=REPO, homepage=page,
                keywords=config["keywords"], privacyPolicyUrl=REPO + "/blob/main/docs/finders/PRIVACY.md",
                termsOfServiceUrl=REPO + "/blob/main/docs/finders/TERMS.md", supportUrl=REPO + "/issues",
                documentationUrl=page, icon="./.claude-plugin/icon.png")


def sources(config):
    """What find.py reads: named sources, the universities, and the single plugins' names for a repository."""
    named = [{k: v for k, v in s.items() if k not in ("wider", "plugin")} for s in config["sources"]]
    universities = [[r["slug"].removeprefix("finder-for-"), r["name"], r["rors"]] for r in CAMPUSES()]
    aliases = {**{name: row["id"] for name, row in singles().items()}, **config["repositories"]}
    return {"sources": named, "aliases": dict(sorted(aliases.items())), "universities": universities}


def generate():
    config = load()
    files = {".claude-plugin/plugin.json": encode(manifest(config)), "LICENSE": (ROOT / "LICENSE").read_bytes()}
    scripts = RESEARCH + "scripts/"
    files |= {scripts + name: (ROOT / "scripts/finders" / name).read_bytes() for name in MODULES}
    files[scripts + "zenodo_text.py"] = (ROOT / "plugins/finder-for-zenodo/scripts/zenodo_text.py").read_bytes()
    files[scripts + "archive_text.py"] = (ROOT / "plugins/finder-for-internet-archive/scripts/archive_text.py").read_bytes()
    files |= {f"{scripts}finders/{name}.py": path.read_bytes() for name, path in FINDERS.items()}
    files[scripts + "finders/directory.py"] = directory_finder()
    files[scripts + "finders/zenodo.py"] = changed(
        FINDERS["zenodo"].relative_to(ROOT),
        ('BASE = "https://zenodo-finder.johnetordoff.chatgpt.site"\n', f'BASE = "{REPO}"\n'), ('BASE + "/support)"', 'BASE + ")"'))
    files |= {RESEARCH + "data/" + name: data for name, data in split(repositories()).items()}
    known = sources(config)
    files[RESEARCH + "data/sources.json"] = (json.dumps(known, ensure_ascii=False, indent=1) + "\n").encode()
    # Study Ledger's code is the newer one. OSF Open adds the script that a skill can run.
    files[OSF + "scripts/osf.py"] = (ROOT / "plugins/osf-open/skills/review-study/scripts/osf.py").read_bytes()
    files |= {f"{OSF}scripts/{name}": (ROOT / "study-ledger" / name).read_bytes() for name in ("osf_api.py", "tools.json")}
    files[OSF + "scripts/server.py"] = osf_tools()
    version = json.loads((ROOT / "study-ledger/plugin.json").read_text(encoding="utf-8"))["version"]
    files[OSF + "scripts/plugin.json"] = encode({"name": "study-ledger", "version": version})
    batch = ROOT / "plugins/study-ledger-review-claude-code"
    files |= {f"{OSF}scripts/{path.relative_to(batch).as_posix()}": path.read_bytes()
              for path in (batch / "cases.json", batch / "chatgpt/osf.mjs", *sorted((batch / "review").glob("*.mjs")))}
    files[OSF + "scripts/chatgpt/osf.mjs"] = changed(
        "plugins/study-ledger-review-claude-code/chatgpt/osf.mjs",
        ('    data.review_url = "https://study-ledger-research.pages.dev/review";\n', ""),
        ("compare the full manuscript locally in Study Ledger Review", "compare the full manuscript in this conversation"))
    for item in config["skills"]:
        files.update(skill(item))
    for name in WRITTEN:
        if (OUTPUT / name).is_file():
            files[name] = (OUTPUT / name).read_bytes()
    files["skills/translate-paper/scripts/web.py"] = files[FUNDING + "scripts/web.py"]
    return {OUTPUT / name: data for name, data in files.items()}


def catalog_entries():
    config = load()
    yield dict(name=config["name"], source="./" + OUTPUT.relative_to(ROOT).as_posix(),
               description=config["description"], version=config["version"], displayName=config["displayName"])


if __name__ == "__main__":
    marketplace_main(__doc__, OUTPUT, generate)
