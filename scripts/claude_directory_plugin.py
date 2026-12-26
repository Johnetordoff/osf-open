"""Build Open Scholarship Finders for Anthropic's plugin directory: skills and lists, without any script.

The directory takes no scripts from a personal account, and 500 KiB of text in all. It refused version 0.4.0 over
images that it cannot check, so this edition has no image or font, no icon, and no text that names an image or font file.
So the skills here use Claude's own page reading and web search. The scripts stay in the edition that the GitHub
marketplace installs, which scripts/claude_bundle.py builds. This edition has no marketplace entry. This script writes the manifest, the license, the lists and the language guides,
and refuses files that the directory does not take. The other files are written by hand in the plugin itself.

Run it after scripts/claude_bundle.py. Nothing here uses the network.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import claude_bundle  # noqa: E402
from repository_finders import marketplace_main  # noqa: E402

OUTPUT = ROOT / "plugins/open-scholarship-finders"
SCRIPTED = claude_bundle.OUTPUT
SUFFIXES = {".md", ".json"}
# An image or font file name, or an image inside the text. Words such as "image" or "figure" are fine.
ASSET = re.compile(r"\.(?:png|apng|jpe?g|gif|webp|avif|bmp|ico|icns|tiff?|heic|svgz?|woff2?|ttf|otf|ttc|eot)\b"
                   r"|data:(?:image|font)/|<(?:img|svg|picture)\b|!\[|@font-face", re.I)
TEXT_LIMIT = 480 * 1024  # The directory stops at 500 KiB. This leaves some room.
# The same sentence is in every language guide of the script edition. Nothing here needs Python.
PYTHON = (" These tools require local Python 3.10 or later.", " تتطلّب هذه الأدوات تثبيت Python 3.10 أو إصدار أحدث على جهازك.",
          "请在本地安装 Python 3.10 或更高版本。", " Ces outils nécessitent Python 3.10 ou une version ultérieure installée localement.",
          " Для работы нужен установленный на устройстве Python версии 3.10 или новее.",
          " Estas herramientas requieren una instalación local de Python 3.10 o posterior.")
FOOTER = ("openscholarshipframework.org/help/", "John Edward Tordoff", "Center for Open Science")


def scripted(name):
    return (SCRIPTED / "skills" / name).read_text(encoding="utf-8")


def language_guide(skill):
    """The skill's examples in six languages, with the short phrases that the script edition keeps in SKILL.md."""
    text = scripted(f"{skill}/references/six-languages.md")
    for sentence in PYTHON:
        if text.count(sentence) != 1:
            raise SystemExit(f"{skill} no longer says: {sentence}")
        text = text.replace(sentence, "")
    if "Python" in text:
        raise SystemExit(f"The language guide of {skill} still mentions Python.")
    # The README has the links and the notices that end each section of the script edition's guide.
    text = "\n\n".join(part.strip("\n") for part in text.split("\n\n") if not any(word in part for word in FOOTER) and part.strip())
    cues = scripted(f"{skill}/SKILL.md").split("Use these cues in the selected language", 1)[1].split("\n\n", 2)[1]
    return (text.rstrip() + "\n\n## Short phrases\n\n" + cues + "\n").encode()


def universities(known):
    return [[name, " ".join(rors)] for _, name, rors in known["universities"]]


def repositories(known):
    """The reviewed repositories, then the other ones in the United States that OpenAlex can search."""
    rows = {}
    for path in sorted((SCRIPTED / "skills/find-research/data").glob("repositories-*.json")):
        rows |= {r["id"]: r for r in (dict(zip(claude_bundle.COLUMNS, row)) for row in json.loads(path.read_text(encoding="utf-8")))}
    reviewed = list(dict.fromkeys(known["aliases"].values()))
    others = [k for k, r in rows.items() if r["route"] == "OpenAlex" and r["country"] == "US" and k not in reviewed]
    return [[r["route"], r["id"], r["name"], "" if r["institution"].casefold() in r["name"].casefold() else r["institution"], r["country"]]
            for r in (rows[k] for k in reviewed + others)]


def agencies():
    """Code, name, level, parent and OpenAlex ID. An agency that OpenAlex does not list cannot be searched.

    A code that only repeats a registry number is left out where no other line names it.
    """
    rows = [row for row in json.loads(scripted("trace-us-funding/data/agencies.json")) if row[5]]
    used = {row[3] for row in rows} | {code for row in funded_repositories() for code in row[2].split()}
    listed = {row[0] for row in rows}
    return [[code if code in used or not code.startswith("OFR-") else "", name, level[0].upper(),
             parent if parent in listed else "", alex]
            for code, name, level, parent, _, alex in rows]


def funded_repositories():
    return [[name, url, " ".join(codes), key] for key, name, url, _, codes, *_ in json.loads(scripted("trace-us-funding/data/repositories.json"))]


def courts():
    rows = json.loads(scripted("find-court-sources/scripts/court-catalog.json"))
    listed = [r for r in rows if r["id"].startswith("govinfo:")]
    others = [r for r in rows if not r["id"].startswith("govinfo:")]
    yield "govinfo-courts.json", [[r[k] for k in ("govinfo_code", "name", "circuit", "rss_index_listed")] for r in listed]
    yield "other-courts.json", [[r[k] for k in ("id", "name", "kind", "region", "source_url", "evidence_url", "access", "status", "notes")]
                                for r in others]


def manifest(config):
    page = f"{claude_bundle.REPO}/tree/main/{OUTPUT.relative_to(ROOT).as_posix()}"
    kept = {key: value for key, value in claude_bundle.manifest(config).items() if key != "icon"}
    return dict(kept, version=config["directoryVersion"], homepage=page, documentationUrl=page)


def problems(files):
    """What the directory would refuse in these files, by name and content."""
    size = 0
    for name, data in files.items():
        path = Path(name)
        if path.suffix not in SUFFIXES and name != "LICENSE":
            yield f"{name} is not Markdown or JSON."
        size += len(data)
        if data.startswith(b"#!") or b"\0" in data:
            yield f"{name} looks like a program."
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            yield f"{name} is not text."
            continue
        if found := ASSET.search(text):
            yield f"{name} has an image or font, or names one: {found[0]}"
        if path.suffix == ".json":
            value = json.loads(text)
            if name == ".claude-plugin/plugin.json" and "icon" in value:
                yield f"{name} names an icon."
    if size > TEXT_LIMIT:
        yield f"The text files hold {size:,} bytes. The limit here is {TEXT_LIMIT:,}."


def generate():
    config, known = claude_bundle.load(), json.loads(scripted("find-research/data/sources.json"))
    files = {".claude-plugin/plugin.json": claude_bundle.encode(manifest(config)), "LICENSE": (ROOT / "LICENSE").read_bytes()}
    lists = {"find-research/data/universities.json": universities(known), "find-research/data/repositories.json": repositories(known),
             "trace-us-funding/data/agencies.json": agencies(), "trace-us-funding/data/repositories.json": funded_repositories(),
             "trace-us-funding/data/portals.json": json.loads(scripted("trace-us-funding/data/portals.json")),
             **{"find-court-sources/data/" + name: rows for name, rows in courts()}}
    files |= {"skills/" + name: claude_bundle.lines(rows) for name, rows in lists.items()}
    for path in sorted((SCRIPTED / "skills").glob("*/references/six-languages.md")):
        skill = path.parts[-3]
        files[f"skills/{skill}/references/six-languages.md"] = language_guide(skill)
    skills = [path.name for path in sorted((SCRIPTED / "skills").iterdir())]
    written = ["README.md", *(f"skills/{name}/SKILL.md" for name in skills),
               *(f"skills/{name}.md" for name in ("find-research/references/sources", "review-published-paper/references/interpretation",
                                                  "find-court-sources/references/guide"))]
    files |= {name: (OUTPUT / name).read_bytes() for name in written}
    if found := list(problems(files)):
        raise SystemExit("\n".join(found))
    return {OUTPUT / name: data for name, data in files.items()}


if __name__ == "__main__":
    marketplace_main(__doc__, OUTPUT, generate)
