"""Build isolated, reproducible Review candidates. Never submit or install them."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = ROOT.parent
SPEC = spec_from_file_location("release_route", REPO / "analytics/check_release_route.py")
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
NAME = "study-ledger-review"
VERSION = "0.3.2"
DESCRIPTION = "Compare public OSF plans and preprints, check cited evidence and screen studies with Study Ledger Review."
OWL = "052928257b6d02b97af1711ab7a6f64dc9320c4adbbd5bf498d293649f81d93c"
ORIGIN = "https://open-scholarship-analytics.john-e-tordoff.workers.dev"
HOME = "https://study-ledger-research.pages.dev/review"
CONFIG = {
    "antigravity": "mcp_config.json", "gemini-cli": "gemini-extension.json",
    "claude-code": ".mcp.json", "claude": ".mcp.json",
    "codex": "mcp.json", "chatgpt": "mcp.json", "deepseek": "harness/cordis.patch.yml"
}
INSTALL = {
    "antigravity": "Run `agy plugin validate . --strict`, then `agy plugin install .` if validation succeeds.",
    "gemini-cli": "Run `gemini extensions install .` and review the prompts, then `gemini extensions list`.",
    "claude-code": "Run `claude plugin validate . --strict`. In an isolated session, load this folder using `claude --plugin-dir .`.",
    "claude": "Where custom plugin uploads are supported, import the ZIP. Otherwise add the named route as a remote connector.",
    "codex": "For an isolated local configuration, use `codex mcp add study-ledger --url {url}`. Read skills/review-study/SKILL.md from the extracted folder. A marketplace install also loads the skill.",
    "chatgpt": "Where supported, import the ZIP or add the named route as a remote MCP connection without authentication.",
    "deepseek": "For a temporary DeepSeek Harness configuration use `dsh web --patch \"$PWD/harness/cordis.patch.yml\"`. This overlay connects the tools. Read skills/review-study/SKILL.md separately."
}


def encoded(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def endpoint(platform):
    if platform not in CONFIG:
        raise ValueError("Unsupported platform")
    return f"{ORIGIN}/mcp/{platform}"


def manifests(platform):
    url = endpoint(platform)
    common = dict(name=NAME, version=VERSION, description=DESCRIPTION)
    if platform == "antigravity":
        return {"plugin.json": {**common, "name": "study-ledger", "displayName": "Study Ledger Review",
                    "logo": "assets/icon.png", "homepage": HOME, "author": {"name": "John Tordoff"},
                    "license": "MIT"},
                "mcp_config.json": {"mcpServers": {"study-ledger": {"serverUrl": url}}}}
    if platform == "gemini-cli":
        return {"gemini-extension.json": {**common, "mcpServers": {"study-ledger": {"httpUrl": url}}}}
    if platform in ("claude", "claude-code"):
        return {".claude-plugin/plugin.json": {**common, "author": {"name": "John Tordoff"},
                    "license": "MIT", "homepage": HOME,
                    "privacyPolicyUrl": ORIGIN + "/privacy", "network": {"hosts": [ORIGIN.split("//")[1]]},
                    "displayName": "Study Ledger Review"},
                ".mcp.json": {"mcpServers": {"study-ledger": {"type": "http", "url": url}}}}
    if platform == "deepseek":
        return {"harness/package.json": {**common, "name": "dsh-study-ledger-review",
                    "private": True, "license": "MIT", "dsh": {"bundle": {"patch": "./cordis.patch.yml"}}},
                "harness/cordis.patch.yml": [{"insert": [{"id": "mcp-study-ledger",
                    "name": "@deepseek-ai/dsh-mcp-client",
                    "config": {"serverName": "study-ledger", "transport": "streamable-http", "url": url}}]}]}
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf8"))
    manifest.update(common)
    interface = manifest["extensions"]["com.openai"]["interface"]
    interface.update(displayName="Study Ledger Review", websiteURL=HOME,
                     longDescription=DESCRIPTION + " The companion browser and local tools screen outcomes, sample sizes and analyses, check Finder identifiers and export cited batch reports.")
    key = "osf-open" if platform == "codex" else "study-ledger"
    return {"plugin.json": manifest,
            "mcp.json": {"$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
                         "mcpServers": {key: {"type": "streamable-http", "url": url,
                                              "extensions": {"com.openai": {"auth": {"type": "none"}}}}}}}


def validate(platform, data):
    settings = json.loads(data, object_pairs_hook=GATE.unique_fields)
    if settings != manifests(platform)[CONFIG[platform]]:
        raise ValueError("Runtime settings differ from the approved platform configuration")
    return GATE.check(platform, data.decode())


def candidate(platform, gateway):
    owl = (REPO / "marketing/finder-logos/master.png").read_bytes()
    if sha256(owl).hexdigest() != OWL:
        raise ValueError("Unverified framework logo")
    setup = INSTALL[platform].format(url=endpoint(platform))
    docs = (HERE / "USAGE.md").read_text(encoding="utf8")
    docs += f"\n## {platform} candidate\n\n{setup}\n\nMeasured route · `{endpoint(platform)}`\n"
    local = ["review/" + part + ".mjs" for part in ("cli", "engine", "finder", "runner", "report")]
    files = {p: (ROOT / p).read_bytes() for p in ["LICENSE", "chatgpt/osf.mjs", "review/institutions.json", "review/INSTITUTIONS.md", *local]}
    files.update({"Publishing-Gateway.html": gateway, "assets/icon.png": owl, "assets/icon-dark.png": owl,
                  "README.md": docs.encode(), "cases.json": (HERE / "cases.json").read_bytes(),
                  "skills/review-study/SKILL.md": (HERE / "SKILL.md").read_bytes()})
    files.update({p: encoded(obj) for p, obj in manifests(platform).items()})
    return files


def build(out):
    out = Path(out).resolve()
    if out.is_relative_to(ROOT / "downloads") or out.is_relative_to(ROOT / "releases"):
        raise ValueError("Historical release directories are immutable")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Use a fresh output directory")
    gateway = subprocess.check_output([sys.executable, str(ROOT / "review/build_gateway.py")])
    rows = []
    with TemporaryDirectory(dir=out) as folder:
        for platform, member in CONFIG.items():
            files = candidate(platform, gateway)
            path = Path(folder) / f"{NAME}-{platform}.zip"
            with ZipFile(path, "x") as archive:
                for name, data in sorted(files.items()):
                    info = ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
            with ZipFile(path) as archive:
                if archive.testzip() or archive.namelist() != sorted(files):
                    raise ValueError("Invalid archive")
                if any(archive.read(k) != v for k, v in files.items()):
                    raise ValueError("Archive content mismatch")
                validate(platform, archive.read(member))
            rows.append(sha256(path.read_bytes()).hexdigest() + "  " + path.name + "\n")
        (Path(folder) / "SHA256SUMS").write_text("".join(rows), encoding="utf8")
        for path in Path(folder).iterdir():
            path.rename(out / path.name)
    return rows


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print("".join(build(parser.parse_args().out)), end="")
