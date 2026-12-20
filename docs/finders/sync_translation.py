#!/usr/bin/env python3
"""Copy the common translation skill into standalone Finder package directories.
Run with explicit plugin roots; --check is safe for release CI.
"""
from pathlib import Path
import argparse
import json
import sys

SKILL = "open-scholarship-scientific-translation"
GUIDE = Path("skills/research-user-guide/SKILL.md")
MARKER = "## Built-in scientific translation"
LINK = """
## Built-in scientific translation
For translation requests use the bundled `../open-scholarship-scientific-translation/SKILL.md` workflow. Reuse the exact verified result in this conversation rather than repeating retrieval. Translate eligible source content into Spanish, Bengali, Kiswahili or the requested language while maintaining source attribution and scope. Example: Find a relevant paper and translate its permitted abstract into Spanish; show the original DOI and the translated title. For full text, distinguish host retrieval/access rights from this Finder’s own metadata capabilities.
"""
def sync(root, canonical, check):
    if not (root / "plugin.json").is_file() or not (root / GUIDE).is_file():
        raise ValueError(f"{root}: expected a plugin manifest and research user guide")
    manifest = json.loads((root/"plugin.json").read_text(encoding="utf-8"))
    dest = root/"skills"/SKILL/"SKILL.md"
    guide = root/GUIDE
    current = guide.read_text(encoding="utf-8")
    valid = dest.is_file() and dest.read_bytes() == canonical and MARKER in current and f"../{SKILL}/SKILL.md" in current
    if check:
        return valid
    if not dest.is_file() or dest.read_bytes() != canonical:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(canonical)
    if MARKER not in current:
        guide.write_text(current.rstrip()+"\n\n"+LINK.strip()+"\n", encoding="utf-8")
    elif f"../{SKILL}/SKILL.md" not in current:
        raise ValueError(f"{root}: guide marker exists but canonical link is absent; resolve manually")
    assert json.loads((root/"plugin.json").read_text(encoding="utf-8")) == manifest
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("roots",type=Path,nargs="+")
    p.add_argument("--canonical",type=Path,default=Path(__file__).resolve().parent/"shared-skills"/SKILL/"SKILL.md")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    canonical=args.canonical.read_bytes()
    if not canonical.startswith(b"---\nname: open-scholarship-scientific-translation\n"):
        p.error("canonical file has incorrect skill identity")
    failed=[]
    for root in args.roots:
        try:
            if not sync(root, canonical, args.check): failed.append(str(root))
        except (OSError,ValueError) as ex:
            print(ex,file=sys.stderr); failed.append(str(root))
    if failed:
        print("Translation integration missing or inconsistent:", *failed, sep="\n",file=sys.stderr)
        return 1
    print(f"{len(args.roots)} Finder package(s) synchronized or verified")
    return 0

if __name__=="__main__":
    sys.exit(main())
