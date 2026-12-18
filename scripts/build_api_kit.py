"""Build the standalone Python API kit from a strict source allowlist. Run from any directory."""
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.1"
NAME = "osf-open-api-kit-" + VERSION
FILES = (
    "LICENSE", "CHECKS.md", "api-kit/AGENTS.md", "api-kit/plugin-discovery.json",
    "tests/test_discovery.py", "api-kit/OSF-API-Field-Guide.html",
    "osf_api.py", "osf_read.py", "osf_bench.py", "osf_check.py",
    "checks/baseline.json", "checks/repeat-2.json", "checks/repeat-3.json",
    "checks/lookup-bench.json", "checks/study-bench.json",
    "tests/test_api.py", "tests/test_bench.py", "tests/test_checks.py",
    "tests/test_study.py", "tests/test_read.py",
)


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / (NAME + ".zip")
    items = {}
    for path in FILES:
        source = ROOT / path
        if source.resolve() != source or not source.is_file():
            raise ValueError("Missing or non-regular release input " + path)
        name = "README.md" if path == "CHECKS.md" else path.removeprefix("api-kit/")
        items[name] = source.read_bytes()
    items["VERSION"] = (VERSION + "\n").encode()
    # Fixed dates and stored bytes keep checksums independent of the zlib version.
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as out:
        for name, data in sorted(items.items()):
            entry = zipfile.ZipInfo(NAME + "/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data)
    with zipfile.ZipFile(archive) as result:
        if result.testzip() or len(result.infolist()) != len(items):
            raise ValueError("Archive validation failed")
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    (destination / (NAME + ".sha256")).write_text(f"{sha}  {archive.name}\n", encoding="ascii")
    return sha


if __name__ == "__main__":
    print(build(ROOT / "dist"))
