"""Build an author upload from the public configuration without private app bindings."""
import argparse
import json
from pathlib import Path
import struct
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("origin", help="Verified HTTPS origin serving /mcp and the four public pages")
    cli.add_argument("icon", type=Path, help="Square PNG export of icon.svg")
    cli.add_argument("--demo", help="Verified, publicly playable recording URL")
    cli.add_argument("--output", type=Path, default=ROOT / "dist" / "Study-Ledger-ChatGPT.zip")
    args = cli.parse_args()
    origin = args.origin.rstrip("/")
    u = urlsplit(origin)
    assert u.scheme == "https" and u.hostname and u.netloc == u.hostname and not (u.query or u.fragment or u.path)
    manifest = json.loads((ROOT / "plugin.json").read_text())
    manifest.update(name="study-ledger", homepage=origin)
    ext = manifest["extensions"]["com.openai"]
    ui = ext["interface"]
    ui.update(websiteURL=origin + "/", supportURL=origin + "/support",
              privacyPolicyURL=origin + "/privacy", termsOfServiceURL=origin + "/terms",
              composerIcon="./assets/icon.png", logo="./assets/icon.png")
    assert len(ui["shortDescription"]) <= 30 and len(ui["displayName"]) <= 30
    assert ui["category"] == "Scientific Research"
    assert len(ui["defaultPrompt"]) <= 128
    review = ext["review"] = json.loads((HERE / "review.json").read_text())
    ext["publication"] = {"countries": [], "release_notes": "Compare public registrations and preprints, check explicit links and calendar dates, and explore source metadata with citations."}
    if args.demo:
        demo = urlsplit(args.demo)
        assert demo.scheme == "https" and demo.hostname and not demo.username and not demo.password
        review["demo_recording_url"] = args.demo
    tools = json.loads((ROOT / "tools.json").read_text())
    cases = review["test_cases"]
    assert len(cases["positive"]) == 5 and len(cases["negative"]) == 3
    assert {t["name"] for t in tools} == {c["tools_triggered"] for c in cases["positive"]}
    assert all(t["annotations"]["readOnlyHint"] and t["annotations"]["openWorldHint"]
               and not t["annotations"]["destructiveHint"] for t in tools)
    assert "apps" not in manifest and "apps" not in ext
    remote = {"type": "streamable-http", "url": origin + "/mcp",
              "extensions": {"com.openai": {"auth": {"type": "none"}}}}
    mcp = {"$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
           "mcpServers": {"study-ledger": remote}}
    icon = args.icon.read_bytes()
    assert icon[:8] == b"\x89PNG\r\n\x1a\n" and len(icon) <= 5 * 1024**2
    w, h = struct.unpack(">II", icon[16:24])
    assert w == h and w >= 256
    dark = (ROOT / "assets/icon-dark.png").read_bytes()
    assert dark[:8] == b"\x89PNG\r\n\x1a\n"
    files = {"assets/icon-dark.png": dark, "plugin.json": json.dumps(manifest, indent=2).encode(),
             "mcp.json": json.dumps(mcp, indent=2).encode(), "assets/icon.png": icon,
             "skills/review-study/SKILL.md": (ROOT / "skills/review-study/SKILL.md").read_bytes(),
             "LICENSE": (ROOT / "LICENSE").read_bytes()}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(args.output, "w", ZIP_DEFLATED) as z:
        for key, value in files.items():
            z.writestr(key, value)
    with ZipFile(args.output) as z:
        assert z.testzip() is None and sorted(z.namelist()) == sorted(files)
        assert all(z.read(k) == v for k, v in files.items())
        assert json.loads(z.read("mcp.json")) == mcp
    print(args.output, "includes demo URL" if args.demo else "DRAFT, recording missing")


if __name__ == "__main__":
    main()
