#!/usr/bin/env python3
"""Build a local Internet Archive deposit package with a SHA-256 manifest. Offline; never uploads."""
import argparse, datetime as dt, hashlib, json, re, shutil, sys
from pathlib import Path

REQUIRED = ("identifier", "mediatype", "title", "creator", "description", "rights")
MIB = 1024 * 1024

def main():
    p = argparse.ArgumentParser(); p.add_argument("--metadata", required=True); p.add_argument("--out", required=True)
    p.add_argument("--mode", choices=("record", "selected", "snapshot"), default="snapshot"); p.add_argument("files", nargs="*")
    a = p.parse_args()
    try:
        meta = json.loads(Path(a.metadata).read_text(encoding="utf-8"))
        if not isinstance(meta, dict): raise ValueError("metadata must be one JSON object")
        ident = meta.get("identifier")
        if ident is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{4,79}", str(ident)): raise ValueError("identifier needs 5-80 letters, digits, dots, dashes or underscores")
        files = [Path(f) for f in a.files]
        if a.mode == "record" and files: raise ValueError("record mode takes no files")
        if a.mode != "record" and not files: raise ValueError("choose at least one file")
        if len(files) > 20: raise ValueError("over the 20 file limit")
        names = [f.name for f in files] + ["research-record.json", "research-manifest.json"]
        if len({n.lower() for n in names}) != len(names): raise ValueError("two files share a name")
        for f in files:
            if f.is_symlink() or not f.is_file(): raise ValueError(f"not a regular file: {f}")
            if f.stat().st_size > 16 * MIB: raise ValueError(f"over 16 MiB: {f.name}")
        if sum(f.stat().st_size for f in files) > 64 * MIB: raise ValueError("over 64 MiB in total")
        out = Path(a.out); out.mkdir(parents=True, exist_ok=False)
        rows = []
        for f in files:
            shutil.copyfile(f, out / f.name); data = (out / f.name).read_bytes()
            rows.append({"name": f.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        (out / "research-record.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        if a.mode == "snapshot":
            made = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            (out / "research-manifest.json").write_text(json.dumps({"created_utc": made, "files": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError) as e:
        print(json.dumps({"error": str(e)})); return 2
    print(json.dumps({"status": "prepared locally, not uploaded", "folder": str(out), "missing_required": [k for k in REQUIRED if not meta.get(k)], "files": rows}, indent=2, ensure_ascii=False)); return 0

if __name__ == "__main__": sys.exit(main())
