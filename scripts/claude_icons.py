"""Draw plugin icons as simple SVGs and render the PNG copies that Claude's directory accepts.

Edit marketing/finder-logos/icons.tsv, then run this script. Rendering needs Pillow and Node.js
with Playwright. --check needs neither.
"""
import argparse
import csv
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "marketing/finder-logos"
sys.path[:0] = [str(BRAND), str(ROOT / "scripts")]
import claude_bundle  # noqa: E402
import claude_ports  # noqa: E402
from motifs import IVORY, MOTIFS, OWL  # noqa: E402
from repository_finders import catalog_entries  # noqa: E402

# Owner-approved artwork that already existed is reused byte for byte.
APPROVED = json.loads((BRAND / "approved.json").read_text())["approved"]
# The build scripts copy these two products' artwork from their source folders into each package.
SOURCES = {"osf-open": ROOT, "study-ledger": ROOT / "study-ledger"}
LETTERS = json.loads((BRAND / "letters.json").read_text())
HASH = b"SVG-SHA256"
RENDER = """
const {chromium} = require('playwright');
const {readFileSync} = require('fs');
(async () => {
  const jobs = JSON.parse(readFileSync(process.argv[2]));
  const browser = await chromium.launch();
  const page = await browser.newPage({viewport: {width: 512, height: 512}});
  for (const [svg, png] of jobs) {
    await page.setContent('<body style="margin:0">' + readFileSync(svg, 'utf8').replace('<svg', '<svg style="display:block"'));
    await page.screenshot({path: png});
  }
  await browser.close();
})();
"""


def label(text, color):
    width = sum(LETTERS[c][0] for c in text)
    scale = min(.058, 440 / width)
    x, glyphs = 0, []
    for c in text:
        if LETTERS[c][1]:
            glyphs.append(f'<path transform="translate({x})" d="{LETTERS[c][1]}"/>')
        x += LETTERS[c][0]
    return (f'<g fill="{color}" transform="translate({256 - width * scale / 2:.1f} 464) scale({scale:.4f})">'
            + "".join(glyphs) + "</g>")


def draw(row):
    motif = MOTIFS[row["motif"]]
    for name, value in ("C", row["color"]), ("A", row["accent"]), ("B", IVORY):
        motif = motif.replace(f'"{name}"', f'"{value}"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">'
            f'<title>{row["label"].replace("&", "&amp;")}</title><rect width="512" height="512" fill="{IVORY}"/>'
            f'<g transform="translate(109 -36) scale(.235)">{OWL}</g>'
            f'<g transform="translate(176 232) scale(1.6)">{motif}</g>{label(row["label"], row["color"])}</svg>\n').encode()


def icons():
    """Yield each plugin's name, folder and SVG. The SVG is None where approved artwork is reused."""
    entries = [*claude_bundle.catalog_entries(), *catalog_entries(claude=True), *claude_ports.catalog_entries()]
    folders = {**SOURCES, **{e["name"]: ROOT / e["source"] for e in entries if isinstance(e["source"], str)}}
    with (BRAND / "icons.tsv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            name = row["plugin"]
            if name.startswith("r1/"):
                name, = {"finder-for-r1-" + name[3:], "r1-affiliation-" + name[3:]} & folders.keys()
            yield name, folders.pop(name), draw(row)
    for name in APPROVED.keys() & folders.keys():
        yield name, folders.pop(name), None


def places(name, folder, svg):
    """Every PNG that shows this icon. One ivory tile serves both themes, so the dark copy is the same image."""
    found = [] if name in SOURCES else [folder / ".claude-plugin/icon.png"]
    # Other scripts copy the reused artwork to assets/.
    if svg is not None and (folder / "assets").is_dir():
        found += [folder / "assets/icon.png", folder / "assets/icon-dark.png"]
    return found


def png_info(data):
    """Return the width, height and recorded SVG hash of a PNG."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, digest = 8, None
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if kind == b"tEXt" and body.startswith(HASH + b"\0"):
            digest = body[len(HASH) + 1:].decode()
        at += size + 12
    return (*struct.unpack(">II", data[16:24]), digest)


def current(data, svg):
    return bool(data) and png_info(data) == (512, 512, hashlib.sha256(svg).hexdigest())


def stale():
    problems, drawn = [], set()
    for name, folder, svg in icons():
        images = {png.read_bytes() if png.is_file() else b"" for png in places(name, folder, svg)}
        data = min(images)
        if svg is None:
            good = hashlib.sha256(data).hexdigest() == APPROVED[name]["icon.png"]
        else:
            source = BRAND / f"svg/{name}.svg"
            drawn.add(source)
            good = (source.is_file() and source.read_bytes() == svg and len(images) == 1 and current(data, svg))
        if not good:
            problems.append(name)
    return problems + [p.name for p in (BRAND / "svg").glob("*") if p not in drawn]


def render():
    from PIL import Image, PngImagePlugin
    with TemporaryDirectory() as tmp:
        jobs = []
        for name, folder, svg in icons():
            targets = places(name, folder, svg)
            if svg is None:
                targets[0].write_bytes((BRAND / name / "icon.png").read_bytes())
                continue
            source = BRAND / f"svg/{name}.svg"
            source.parent.mkdir(exist_ok=True)
            source.write_bytes(svg)
            # Approval is for exact bytes, so an image that is still current is copied and not drawn again.
            kept = next((data for data in (p.read_bytes() for p in targets if p.is_file()) if current(data, svg)), None)
            if kept:
                for target in targets:
                    target.write_bytes(kept)
                continue
            jobs.append((source, Path(tmp) / f"{name}.png", targets, svg))
        script, listing = Path(tmp) / "render.cjs", Path(tmp) / "jobs.json"
        script.write_text(RENDER)
        listing.write_text(json.dumps([[str(a), str(b)] for a, b, *_ in jobs]))
        if jobs:
            subprocess.run(["node", script, listing], check=True)
        for _, shot, targets, svg in jobs:
            info = PngImagePlugin.PngInfo()
            info.add_text(HASH.decode(), hashlib.sha256(svg).hexdigest())
            for target in targets:
                Image.open(shot).convert("RGB").quantize(64).save(target, optimize=True, pnginfo=info)
    print(f"Drew {len(jobs)} icons.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check icons without writing.")
    if parser.parse_args().check:
        if problems := stale():
            raise SystemExit("Stale icons: " + ", ".join(problems) + ". Run python3 scripts/claude_icons.py.")
        return
    render()


if __name__ == "__main__":
    main()
