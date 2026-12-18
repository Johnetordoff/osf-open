"""Build the anonymous Python bundle separately from the pinned plugin releases."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = "openosf-public"
FILES = (
    "LICENSE", "PUBLIC-CLIENTS.md", "openosf_public.py", "openosf/public.py",
    "osf_api.py", "osf_read.py", "tools.json", "server.py", "plugin.json",
    "study-ledger/LICENSE", "study-ledger/tools.json", "study-ledger/server.py",
    "study-ledger/plugin.json", "study-ledger/osf_api.py",
)


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / (NAME + ".zip")
    with ZipFile(path, "w") as package:
        for name in sorted(FILES):
            source = ROOT / name
            if not source.is_file() or source.resolve() != source:
                raise ValueError("Missing or non-regular bundle input " + name)
            info = ZipInfo(NAME + "/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as package:
        if package.testzip() or len(package.namelist()) != len(FILES):
            raise ValueError("Invalid archive")
    digest = sha256(path.read_bytes()).hexdigest()
    path.with_suffix(".sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    print(build(ROOT / "dist"))
