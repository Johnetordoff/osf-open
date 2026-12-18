"""Install local OpenOSF wheels into a new virtual environment with no network."""
import argparse
from hashlib import sha256
import importlib.metadata
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import sysconfig


def install(dest, compat):
    if sys.version_info < (3, 12) or sys.prefix == sys.base_prefix:
        raise SystemExit("Use Python 3.12+ in a fresh virtual environment.")
    names = ["openosf"] + (["osfclient"] if compat else [])
    commands = ["openosf"] + (["osf"] if compat else [])
    packages = ["openosf"] + (["openosf-compat", "osfclient"] if compat else [])
    if any(importlib.util.find_spec(n) for n in names):
        raise SystemExit("Package name already used. Choose an empty virtual environment.")
    if any(re.sub("[-_.]+", "-", item.name.lower()) in packages
           for item in importlib.metadata.distributions() if item.name):
        raise SystemExit("A conflicting distribution is installed.")
    directory = Path(sysconfig.get_path("scripts"))
    if any((directory / (n + ext)).exists() for n in commands
           for ext in ("", ".exe", "-script.py", ".cmd")):
        raise SystemExit("A command already exists in this environment.")
    pins = {f: h for h, f in (line.split("  ", 1)
                              for line in (dest / "SHA256SUMS").read_text().splitlines())}
    wheels = []
    for name in ["openosf"] + (["openosf_compat"] if compat else []):
        candidates = list(dest.glob(name + "-*-py3-none-any.whl"))
        if len(candidates) != 1:
            raise SystemExit("Expected exactly one wheel for " + name)
        package = candidates[0]
        if sha256(package.read_bytes()).hexdigest() != pins.get(package.name):
            raise SystemExit("Wheel failed integrity check.")
        wheels.append(str(package.resolve()))
    subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated",
                    "--disable-pip-version-check", "install", "--no-index", "--no-deps",
                    *wheels], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compat", action="store_true", help="Install osf and osfclient too")
    parser.add_argument("--dist", type=Path, default=Path(__file__).resolve().parents[1]/"dist"/"openosf")
    opts = parser.parse_args()
    install(opts.dist, opts.compat)
