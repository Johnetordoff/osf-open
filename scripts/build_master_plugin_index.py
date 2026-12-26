#!/usr/bin/env python3
"""Build the public Master Plugin Index from tracked marketplace metadata.

The index is evidence-conservative: a missing field remains unknown and a
generated/configured client is never promoted to a native or live pass.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
AGENT_MARKETPLACE = ROOT / ".agents" / "plugins" / "marketplace.json"
CODE_SUFFIXES = {".py", ".mjs", ".cjs", ".js", ".ts", ".tsx", ".jsx", ".sh", ".sql"}
SKIP_PARTS = {".git", "node_modules", "__pycache__", "downloads", "dist", "build"}
CORE_GOOGLE = {
    "finder-for-dryad", "finder-for-figshare", "finder-for-harvard-dataverse",
    "finder-for-mendeley-data", "finder-for-pangaea",
    "finder-for-university-repositories", "finder-for-zenodo",
}
ANTIGRAVITY_LIVE_PASS = CORE_GOOGLE - {"finder-for-dryad", "finder-for-university-repositories"}
ANTIGRAVITY_LIVE_BLOCK = {
    "finder-for-dryad": "provider/schema error; no retry recorded",
    "finder-for-university-repositories": "provider index rate-limited; no retry recorded",
}
POLICY_KEYS = {
    "privacyPolicyURL": "privacy", "termsOfServiceURL": "terms",
    "supportURL": "support", "websiteURL": "website",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def local_source(raw):
    if not isinstance(raw, str) or not raw.startswith("./"):
        return None
    path = (ROOT / raw[2:]).resolve()
    return path if path.is_relative_to(ROOT) and path.is_dir() else None


def manifest_for(root: Path | None, name: str):
    if root is None:
        return {}
    for rel in ("plugin.json", ".claude-plugin/plugin.json"):
        path = root / rel
        if path.is_file():
            try:
                value = load(path)
            except (OSError, json.JSONDecodeError):
                continue
            if value.get("name") == name:
                return value
    return {}


def interface(manifest):
    value = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    return value if isinstance(value, dict) else {}


def scope(name: str):
    if name.startswith("finder-for-") or name in {"open-scholarship-finders", "finder-for-r1-universities"}:
        return "finder"
    if "publisher" in name or "editor" in name:
        return "publisher-or-editor"
    if name.startswith("study-ledger"):
        return "study-ledger"
    if "translator" in name:
        return "translator"
    utility = ("review", "conflict", "continuity", "replication", "retraction",
               "reuse-rights", "research-funding", "missing-data", "negative-results")
    if any(token in name for token in utility):
        return "research-utility"
    return "other"


def mcp_evidence(root: Path | None):
    if root is None:
        return {"status": "unavailable", "config": None, "authentication": "unknown"}
    for rel in ("mcp.json", ".mcp.json", "mcp_config.json"):
        path = root / rel
        if not path.is_file():
            continue
        try:
            data = load(path)
            servers = data.get("mcpServers", {})
            if not isinstance(servers, dict) or not servers:
                raise ValueError
            remote = any(isinstance(v, dict) and ("url" in v or v.get("type") in {"http", "sse"}) for v in servers.values())
            environment = any(isinstance(v, dict) and bool(v.get("env")) for v in servers.values())
            stdio = all(isinstance(v, dict) and isinstance(v.get("command"), str) and not ("url" in v) for v in servers.values())
            authentication = "environment-configured" if environment else "none-declared" if stdio else "unknown"
            return {"status": "portable-stdio-candidate" if stdio else "remote-or-mixed",
                    "config": path.relative_to(ROOT).as_posix(), "authentication": authentication,
                    "serverCount": len(servers), "remote": remote}
        except (OSError, ValueError, json.JSONDecodeError):
            return {"status": "invalid-or-unreadable", "config": path.relative_to(ROOT).as_posix(),
                    "authentication": "unknown"}
    return {"status": "skill-only-or-unindexed", "config": None, "authentication": "unknown"}


def google_candidate(name: str, root: Path | None, mcp):
    return bool(root and name.startswith("finder-for-") and (root / "plugin.json").is_file()
                and (root / "mcp.json").is_file() and mcp["status"] == "portable-stdio-candidate")


def explicit_locales(root: Path | None):
    if root is None:
        return None
    path = root / "locales.json"
    if not path.is_file():
        return None
    try:
        value = load(path)
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(value, dict):
        keys = [str(k) for k in value if re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*", str(k))]
        return sorted(keys) or None
    return None


def code_files(root: Path | None):
    if root is None:
        return []
    values = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in CODE_SUFFIXES or any(p in SKIP_PARTS for p in path.parts):
            continue
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        values.append({"path": path.relative_to(ROOT).as_posix(),
                       "hash": hashlib.sha256(raw).hexdigest(),
                       "loc": len(text.splitlines())})
    return values


def incident_map():
    result = {}
    for path in sorted((ROOT / "r1-recovery" / "incidents").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        status = re.search(r"^\*\*(.+?)\*\*", text, re.M)
        slug = re.sub(r"^\d+-", "", path.stem)
        result[slug] = {"path": path.relative_to(ROOT).as_posix(),
                        "status": status.group(1).strip() if status else "unclassified"}
    return result


def linked_incidents(name: str, incidents):
    tail = name.removeprefix("finder-for-r1-").removeprefix("finder-for-")
    matches = []
    for slug, value in incidents.items():
        if len(slug) >= 5 and (tail == slug or tail.startswith(slug + "-") or tail.endswith("-" + slug)):
            matches.append(value)
    return matches


def policy_links(manifest, root: Path | None):
    found = {}
    ui = interface(manifest)
    for source in (manifest, ui):
        for key, label in POLICY_KEYS.items():
            value = source.get(key)
            if isinstance(value, str) and value.startswith("https://"):
                found[label] = value
    if root:
        for filename, label in (("PRIVACY.md", "privacyFile"), ("TERMS.md", "termsFile"),
                                ("CHANGELOG.md", "changeLog"), ("POLICY.md", "policyFile")):
            path = root / filename
            if path.is_file():
                found[label] = path.relative_to(ROOT).as_posix()
    return found


def client_status(name, candidate, codex_names, mcp):
    gemini = {"configuration": "candidate" if candidate else "not-generated",
              "nativeDiscovery": "unverified", "liveUseCase": "unverified", "release": "not-qualified"}
    antigravity = dict(gemini)
    if name in CORE_GOOGLE:
        gemini.update(configuration="staged", nativeDiscovery="pass")
        antigravity.update(configuration="staged", nativeDiscovery="partial-native-install-pass")
        if name in ANTIGRAVITY_LIVE_PASS:
            antigravity["liveUseCase"] = "installed-runtime-search-and-exact-lookup-pass"
        elif name in ANTIGRAVITY_LIVE_BLOCK:
            antigravity["liveUseCase"] = "blocked"
            antigravity["blocker"] = ANTIGRAVITY_LIVE_BLOCK[name]
    if name == "study-ledger":
        gemini.update(configuration="released-candidate", nativeDiscovery="connected", release="pinned-0.3.2")
        antigravity.update(configuration="released-candidate", nativeDiscovery="strict-install-pass", release="pinned-0.3.2")
    return {
        "claude": {"configuration": "marketplace-manifested", "nativeDiscovery": "unverified"},
        "codex": {"configuration": "catalogued" if name in codex_names else "not-catalogued",
                  "nativeDiscovery": "unverified"},
        "geminiCLI": gemini,
        "antigravity": antigravity,
        "consumerGeminiApp": {"availability": "not-claimed"},
        "localGateway": {"configuration": "candidate" if mcp["status"] == "portable-stdio-candidate" else "unverified"},
        "localModelToolCalling": {"status": "unverified"},
    }


def build():
    market = load(MARKETPLACE)
    items = market["plugins"]
    codex_names = {p["name"] for p in load(AGENT_MARKETPLACE).get("plugins", [])}
    names = [p["name"] for p in items]
    if len(names) != len(set(names)):
        raise ValueError("Marketplace names are not unique")
    incidents = incident_map()
    interim = []
    all_hashes = defaultdict(set)
    for item in items:
        name = item["name"]
        root = local_source(item.get("source"))
        manifest = manifest_for(root, name)
        files = code_files(root)
        for value in files:
            all_hashes[value["hash"]].add(name)
        interim.append((item, root, manifest, files))
    entries = []
    for item, root, manifest, files in interim:
        name = item["name"]
        mcp = mcp_evidence(root)
        candidate = google_candidate(name, root, mcp)
        unique = [f for f in files if len(all_hashes[f["hash"]]) == 1]
        shared = [f for f in files if len(all_hashes[f["hash"]]) > 1]
        raw_source = item.get("source")
        archive = raw_source if isinstance(raw_source, dict) else None
        entries.append({
            "id": "osf-open/" + name,
            "name": name,
            "version": item.get("version") or manifest.get("version"),
            "sourcePath": root.relative_to(ROOT).as_posix() if root else None,
            "sourceKind": "local" if root else "pinned-archive" if archive else "unknown",
            "scope": scope(name),
            "publicationState": "tracked-claude-marketplace-entry",
            "repositoryCoverage": {"status": "unreconciled", "description": item.get("description")},
            "authentication": mcp["authentication"],
            "policies": policy_links(manifest, root),
            "upstreamRelease": {"url": archive.get("url"), "sha256": archive.get("sha256")} if archive else None,
            "rateLimit": {"status": "unreconciled", "evidence": []},
            "incidents": linked_incidents(name, incidents),
            "locales": {"explicit": explicit_locales(root), "status": "unreconciled"},
            "code": {"files": len(files), "loc": sum(f["loc"] for f in files),
                     "uniqueFiles": len(unique), "uniqueLoc": sum(f["loc"] for f in unique),
                     "sharedFiles": len(shared), "sharedLoc": sum(f["loc"] for f in shared),
                     "definition": "Physical lines in tracked code extensions; shared means identical SHA-256 content appears in another indexed source."},
            "runtime": mcp,
            "clients": client_status(name, candidate, codex_names, mcp),
            "evidence": (["publication/GOOGLE-NATIVE-QA-2026-12-20.md"] if name in CORE_GOOGLE or name == "study-ledger" else []),
        })
    scope_counts = Counter(e["scope"] for e in entries)
    return {
        "schemaVersion": 1,
        "generatedFrom": {"marketplace": MARKETPLACE.relative_to(ROOT).as_posix(),
                          "currentCount": len(entries), "ownerBaselineCount2026-12-22": 288,
                          "baselineReconciliation": "unresolved: the repository does not contain the Dec. 22 personal-registry enumeration; current tracked marketplace is indexed without deleting entries"},
        "summary": {"entries": len(entries), "localSources": sum(e["sourceKind"] == "local" for e in entries),
                    "scopes": dict(sorted(scope_counts.items())),
                    "portableStdio": sum(e["runtime"]["status"] == "portable-stdio-candidate" for e in entries),
                    "geminiCandidates": sum(e["clients"]["geminiCLI"]["configuration"] in {"candidate", "staged", "released-candidate"} for e in entries),
                    "geminiNativeDiscoveryPass": sum(e["clients"]["geminiCLI"]["nativeDiscovery"] in {"pass", "connected"} for e in entries),
                    "antigravityNativeEvidence": sum(e["clients"]["antigravity"]["nativeDiscovery"] != "unverified" for e in entries),
                    "localModelToolCallingPass": 0},
        "limitations": [
            "No Gemini, Antigravity, Ollama, LM Studio, llama.cpp or MLX executable was available in the Dec. 25 automation environment; prior native evidence is preserved, not replayed.",
            "Configured, staged, installed, native discovery, live use-case and release states are intentionally separate.",
            "Unknown repository coverage, authentication, locales, rate limits and incidents remain unknown until evidence is linked.",
            "Generated and historical release copies are reconciled by marketplace name and are not separate entries.",
        ],
        "entries": entries,
    }


def product_titles(entries):
    """Require a reviewed display title for each stable marketplace identifier."""
    titles = load(ROOT / "plugin-index" / "titles.json")
    ids = {e["name"] for e in entries}
    if set(titles) != ids:
        raise ValueError(f"Update plugin-index/titles.json for {sorted(set(titles) ^ ids)}")
    for key, title in titles.items():
        if (not isinstance(title, str) or not title.strip() or title.strip() != title
                or title.islower() or title in ids or re.search(r"[\[\]|<>\n\r`]", title)
                or re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+", title)):
            raise ValueError(f"Supply a capitalized product title for {key}")
    return titles


def markdown(index):
    titles = product_titles(index["entries"])
    s = index["summary"]
    lines = ["# Master Plugin Index", "",
             "Generated from the tracked Claude marketplace. This is an inventory and compatibility ledger, not a release claim.", "",
             f"- Current tracked entries: **{s['entries']}**", f"- Local source roots: **{s['localSources']}**",
             f"- Portable stdio candidates: **{s['portableStdio']}**",
             f"- Gemini CLI candidates/staged releases: **{s['geminiCandidates']}**",
             f"- Gemini native discovery/connection evidence: **{s['geminiNativeDiscoveryPass']}**",
             f"- Antigravity native evidence: **{s['antigravityNativeEvidence']}**",
             "- Local model tool-calling passes in this index: **0**", "",
             "The owner's Dec. 22 baseline was 288 personal-registry entries. That exact enumeration is not present in the repository; the current marketplace has " + str(s["entries"]) + " entries. The difference is retained for reconciliation rather than guessed or deleted.", "",
             "## Status ledger", "",
             "| Product | Version | Scope | Source | Local gateway | Gemini CLI | Antigravity | Live use case |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in index["entries"]:
        g = e["clients"]["geminiCLI"]
        a = e["clients"]["antigravity"]
        title = titles[e["name"]]
        path = e["sourcePath"]
        source = "Local package" if path else "Pinned archive"
        product = f"[{title}](../{path}/)" if path else f"[{title}](../study-ledger/README.md)"
        scope_label = e["scope"].replace("-", " ").title().replace(" Or ", " or ")
        states = [e["runtime"]["status"], f"{g['configuration']} / {g['nativeDiscovery']}",
                  f"{a['configuration']} / {a['nativeDiscovery']}", a["liveUseCase"]]
        cells = [product, e["version"] or "unknown", scope_label, source,
                 *(s.replace("-", " ") for s in states)]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## Measurement notes", "",
              "Code counts are deterministic physical-line counts over tracked Python, JavaScript/TypeScript, shell and SQL files. Shared code is exact byte-identical code found in another indexed source. No latency, memory or request-count improvement is claimed by this inventory.", "",
              "The [technical index](index.json) includes package IDs, source paths, policies, incidents and client evidence. Update the [product titles](titles.json) when the catalog changes. Keep package IDs in commands and URLs.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    index = build()
    expected = {
        ROOT / "plugin-index" / "index.json": json.dumps(index, indent=2, ensure_ascii=False) + "\n",
        ROOT / "plugin-index" / "README.md": markdown(index),
    }
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, value in expected.items() if not p.is_file() or p.read_text(encoding="utf-8") != value]
        if stale:
            raise SystemExit("Regenerate " + ", ".join(stale))
        return
    for path, value in expected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")


if __name__ == "__main__":
    main()
