"""Verify actual Finder package PNGs against the reviewed source registry (stdlib only)."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = ("icon.png", "icon-dark.png")


def png_hash(path):
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"{path}: not a PNG")
    if struct.unpack(">II", data[16:24]) != (512, 512):
        raise ValueError(f"{path}: expected 512 x 512")
    return hashlib.sha256(data).hexdigest()


def verify(package, registry=HERE / "approved.json"):
    package = Path(package)
    manifest = json.loads((package / "plugin.json").read_text(encoding="utf-8"))
    slug = manifest["name"]
    if not re.fullmatch(r"finder-for-[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Not a Finder manifest")
    approved = json.loads(Path(registry).read_text(encoding="utf-8"))["approved"]
    if slug not in approved:
        raise ValueError(f"{slug}: no reviewed owl artwork yet")
    interface = manifest["extensions"]["com.openai"]["interface"]
    for field, icon in (("logo","icon.png"),("composerIcon","icon.png"),
                        ("logoDark","icon-dark.png"),("composerIconDark","icon-dark.png")):
        if interface.get(field) != "./assets/" + icon:
            raise ValueError(f"{slug}: unexpected {field} asset reference")
    for name in ASSETS:
        expected = approved[slug][name]
        if png_hash(package / "assets" / name) != expected:
            raise ValueError(f"{slug}: unapproved {name} bytes")
    return slug


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+", type=Path)
    args = parser.parse_args()
    for package in args.packages:
        try:
            print("PASS", verify(package))
        except (OSError, ValueError, KeyError) as exc:
            parser.exit(1, f"FAIL: {exc}\n")
