"""Build pure Python wheels and a self-contained CLI using the standard library."""
import argparse
import ast
from base64 import urlsafe_b64encode
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "openosf"
VERSION = next(ast.literal_eval(node.value) for node in
               ast.parse((PACKAGE / "__init__.py").read_bytes()).body
               if isinstance(node, ast.Assign) and node.targets[0].id == "__version__")
TAG = "py3-none-any"
CLIENT = ("__init__", "__main__", "api", "cli", "exceptions", "models", "oauth",
          "policy", "public", "session", "utils")


def archive(path, entries):
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 18, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            zf.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return path


def wheel(dest, name, files, script, summary, dependency=""):
    stem = f"{name}-{VERSION}"
    info = stem + ".dist-info/"
    meta = ("Metadata-Version: 2.3\n"
            f"Name: {name.replace('_', '-')}\nVersion: {VERSION}\n"
            f"Summary: {summary}\nRequires-Python: >=3.12\n"
            "License: MIT\nProject-URL: Source, https://github.com/Johnetordoff/osf-open\n")
    if dependency:
        meta += "Requires-Dist: " + dependency + "\n"
    entries = dict(files)
    entries.update({
        info+"METADATA": (meta + "\n").encode(),
        info+"LICENSE": (ROOT/"LICENSE").read_bytes(),
        info+"entry_points.txt": ("[console_scripts]\n"+script+"\n").encode(),
        info+"WHEEL": ("Wheel-Version: 1.0\nGenerator: openosf\nRoot-Is-Purelib: true\n"
                       f"Tag: {TAG}\n").encode(),
    })
    rec = io.StringIO()
    writer = csv.writer(rec, lineterminator="\n")
    for path, data in sorted(entries.items()):
        digest = urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode("ascii")
        writer.writerow([path, f"sha256={digest}", len(data)])
    writer.writerow([info+"RECORD", "", ""])
    entries[info+"RECORD"] = rec.getvalue().encode()
    return archive(dest / f"{stem}-{TAG}.whl", entries)


def compatibility():
    aliases = {
        "osfclient/__init__.py": "from openosf import OSF, __version__\n__all__ = ['OSF']\n",
        "osfclient/__version__.py": "from openosf import __version__\n",
        "osfclient/__main__.py": (
            "from openosf.cli import main as _main\n\n"
            "def main():\n    return _main(prog='osf')\n\n"
            "if __name__ == '__main__':\n    raise SystemExit(main())\n"),
        "osfclient/models/__init__.py": (
            "from openosf.models import OSFCore, Project, Storage, File, Folder\n"
            "from openosf.session import OSFSession\n"),
    }
    for mod in ("cli", "api", "exceptions", "utils"):
        aliases["osfclient/"+mod+".py"] = f"from openosf.{mod} import *\n"
    for mod, names in {"file": "File, Folder, ContainerMixin, copyfileobj",
                       "core": "OSFCore", "project": "Project", "storage": "Storage"}.items():
        aliases["osfclient/models/"+mod+".py"] = f"from openosf.models import {names}\n"
    aliases["osfclient/models/session.py"] = "from openosf.session import OSFSession\n"
    return {k: v.encode() for k, v in aliases.items()}


def build(dest):
    dest.mkdir(exist_ok=True, parents=True)
    files = {}
    for member in CLIENT:
        f = PACKAGE / (member + ".py")
        data = f.read_bytes()
        compile(data, str(f), "exec")
        files["openosf/"+f.name] = data
    outputs = [
        wheel(dest, "openosf", files, "openosf = openosf.cli:main",
              "Independent OSF file client with transition-aware transfer controls"),
        wheel(dest, "openosf_compat", compatibility(), "osf = osfclient.__main__:main",
              "Opt-in compatibility namespace for openosf", "openosf==" + VERSION),
        archive(dest / "openosf.pyz", {**files, "LICENSE": (ROOT/"LICENSE").read_bytes(),
                 "__main__.py": b"from openosf.cli import main\nraise SystemExit(main(prog='openosf'))\n"}),
    ]
    lines = [f"{sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in outputs]
    (dest/"SHA256SUMS").write_text("".join(lines), encoding="utf-8")
    return outputs


if __name__ == "__main__":
    if sys.version_info < (3, 12):
        raise SystemExit("Build with Python 3.12 or newer")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"dist"/"openosf")
    for product in build(parser.parse_args().out):
        print(product.name)

# pip installs the native client only. Legacy imports and the osf executable
# must always be a separate, deliberate installation.
def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        native = build(Path(tmp))[0]
        (Path(wheel_directory) / native.name).write_bytes(native.read_bytes())
        return native.name


def build_sdist(sdist_directory, config_settings=None):
    import gzip
    import tarfile
    name = f"openosf-{VERSION}"
    dest = Path(sdist_directory) / (name + ".tar.gz")
    members = ["pyproject.toml", "LICENSE", "scripts/build_openosf.py"]
    members.extend(f"openosf/{mod}.py" for mod in CLIENT)
    with dest.open("wb") as output, gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tar:
            for rel in members + ["PKG-INFO"]:
                data = ((ROOT/rel).read_bytes() if rel != "PKG-INFO" else
                        f"Metadata-Version: 2.3\nName: openosf\nVersion: {VERSION}\nRequires-Python: >=3.12\n\n".encode())
                member = tarfile.TarInfo(name + "/" + rel)
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))
    return dest.name
