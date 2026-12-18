"""Create portable public download archives with no personal or development bindings."""
from pathlib import Path
import hashlib
import json
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "downloads"
OUT.mkdir(exist_ok=True)
def encode(obj):
    return (json.dumps(obj, indent=2) + "\n").encode()


def build(name, files):
    target = OUT / name
    with ZipFile(target, "w") as z:
        for path, data in sorted(files.items()):
            info = ZipInfo(path)
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as z:
        assert z.testzip() is None and sorted(z.namelist()) == sorted(files)
        assert all(z.read(k) == v for k, v in files.items())
        for k in files:
            if k.endswith(".json"):
                json.loads(z.read(k))
    return hashlib.sha256(target.read_bytes()).hexdigest() + "  " + name + "\n"


def main():
    base = {p:(ROOT/p).read_bytes() for p in ("LICENSE", "skills/review-study/SKILL.md")}
    cfg = json.loads((ROOT / "plugin.json").read_text())
    if cfg["version"] != "0.3.0":
        raise SystemExit("Historical archive generator. For 0.3.2 use releases/0.3.2/rebuild.py with a separate --out directory.")
    endpoint = json.loads((ROOT / "server.json").read_text())["remotes"][0]["url"]
    assert endpoint == "https://study-ledger-research.pages.dev/mcp"
    remote = {"type":"streamable-http", "url":endpoint,
              "extensions":{"com.openai":{"auth":{"type":"none"}}}}
    mcp = {"$schema":"https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
           "mcpServers":{"study-ledger":remote}}
    chat = {**base, "plugin.json":encode(cfg), "mcp.json":encode(mcp)}
    claude = {k:cfg[k] for k in ("name","version","author","license","description","repository")}
    claude.update(version="0.3.1", displayName="Study Ledger",
                  homepage="https://study-ledger-research.pages.dev/")
    claude["network"] = {"hosts":["study-ledger-research.pages.dev"]}
    cc = {**base, "README.md":(ROOT / "clients/CLAUDE.md").read_bytes(),
          ".claude-plugin/plugin.json":encode(claude),
          ".mcp.json":encode({"mcpServers":{"study-ledger":{"type":"http","url":endpoint}}})}
    if (ROOT.parent / "scripts/marketplace.py").is_file():
        directory = ROOT.parent / "plugins/study-ledger-claude"
        for name, data in cc.items():
            target = directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    digests = build("study-ledger-chatgpt.zip", chat) + build("study-ledger-claude.zip", cc)
    (OUT / "SHA256SUMS").write_text(digests)
    print(digests)


if __name__ == "__main__":
    main()
