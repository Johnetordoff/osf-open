"""Conservative offline preflight for the Zenodo Claude directory candidate.
Not an implementation of Anthropic's validator; no external requests.
"""
import copy
import io
import json
import pathlib
import re
import stat
import struct
import unittest
import zipfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1] / "claude-directory" / "finder-for-zenodo"
MANIFEST = ".claude-plugin/plugin.json"
CONFIG = ".mcp.json"
ICON = ".claude-plugin/icon.png"
GUIDE = "skills/finder-for-zenodo/SKILL.md"
FILES = {MANIFEST, CONFIG, ICON, GUIDE, "LICENSE.md", "README.md"}
KEYS = {"name", "displayName", "version", "description", "author", "license",
        "repository", "keywords", "privacyPolicyUrl", "termsOfServiceUrl",
        "supportUrl", "documentationUrl", "icon"}
BASE = "https://zenodo-finder.johnetordoff.chatgpt.site"
MCP = {"mcpServers": {"finder-for-zenodo": {"type": "http", "url": BASE + "/mcp"}}}
TOOL_NAMES = ("search_zenodo", "inspect_zenodo_record",
              "compare_zenodo_records", "cite_zenodo_record")

def no_duplicate_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)

def png_valid(raw):
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    pos = 8
    chunks = []
    while pos + 12 <= len(raw):
        size, = struct.unpack(">I", raw[pos:pos + 4])
        end = pos + 12 + size
        if end > len(raw):
            return False
        tag = raw[pos + 4:pos + 8]
        payload = raw[pos + 8:pos + 8 + size]
        crc, = struct.unpack(">I", raw[end - 4:end])
        if zlib.crc32(tag + payload) != crc:
            return False
        if not chunks and (tag != b"IHDR" or size != 13 or
                           struct.unpack(">II", payload[:8]) != (512, 512)):
            return False
        chunks.append(tag)
        pos = end
        if tag == b"IEND":
            return pos == len(raw) and b"IDAT" in chunks
    return False

def preflight(members):
    errors = []
    if set(members) != FILES:
        errors.append("unexpected or missing file")
    for name, raw in members.items():
        if len(raw) > 1024 * 1024:
            errors.append("size")
        if name == ICON:
            if not png_valid(raw):
                errors.append("invalid icon")
        else:
            try:
                s = raw.decode("utf-8")
                if s.startswith("#!") or "\x00" in s:
                    errors.append("script or binary")
                if re.search(r"(?im)^\s*(?:curl|wget|npx|uvx|pipx|bun|npm)\s", s):
                    errors.append("download or execution example")
            except UnicodeDecodeError:
                errors.append("non-UTF8")
    try:
        m = no_duplicate_json(members[MANIFEST])
        if not isinstance(m, dict) or set(m) != KEYS:
            errors.append("manifest keys")
        elif (m["name"] != "finder-for-zenodo" or m["version"] != "1.1.2"
              or m["icon"] != "./" + ICON or m["author"] != {"name": "John Tordoff"}
              or any(m[k] != BASE + suffix for k, suffix in (
                  ("privacyPolicyUrl", "/privacy"), ("termsOfServiceUrl", "/terms"),
                  ("supportUrl", "/support"), ("documentationUrl", "/")))):
            errors.append("identity or policy")
    except (KeyError, TypeError, ValueError):
        errors.append("manifest JSON")
    try:
        if no_duplicate_json(members[CONFIG]) != MCP:
            errors.append("remote-only exact MCP config")
    except (KeyError, TypeError, ValueError):
        errors.append("MCP JSON")
    if len(members.get("README.md", b"").split()) < 500:
        errors.append("guide length")
    guide = members.get(GUIDE, b"").decode("utf-8", errors="replace")
    if not guide.startswith("---\nname: finder-for-zenodo\n") or any(t not in guide for t in TOOL_NAMES):
        errors.append("skill/tool mapping")
    return errors

def archive_members(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        seen = {}
        for info in z.infolist():
            name = info.filename
            p = pathlib.PurePosixPath(name)
            if (name in seen or p.is_absolute() or ".." in p.parts or "\\" in name
                or info.is_dir() or stat.S_ISLNK(info.external_attr >> 16)
                or info.file_size > 1024 * 1024):
                raise ValueError("unsafe archive member")
            seen[name] = z.read(info)
        return seen

def directory_members():
    return {p.relative_to(ROOT).as_posix(): p.read_bytes()
            for p in ROOT.rglob("*") if p.is_file() and not p.is_symlink()}

class DirectoryPreflight(unittest.TestCase):
    def setUp(self):
        self.members = directory_members()

    def mutate_json(self, file, fn):
        obj = json.loads(self.members[file])
        fn(obj)
        self.members[file] = json.dumps(obj).encode()

    def test_clean_candidate(self):
        self.assertEqual(preflight(self.members), [])

    def test_reported_network_manifest(self):
        self.mutate_json(MANIFEST, lambda x: x.update(network={"hosts":["zenodo.org"]}))
        self.assertIn("manifest keys", preflight(self.members))

    def test_reported_local_stdio(self):
        self.members[CONFIG] = json.dumps({"mcpServers":{"finder-for-zenodo":{
            "command":"python3","args":["${CLAUDE_PLUGIN_ROOT}/runtime.py"]}}}).encode()
        self.assertIn("remote-only exact MCP config", preflight(self.members))

    def test_local_executable_and_ambiguous_files(self):
        for name in ("runtime.py", "mcp.json", "plugin.json", "AGENTS.md", "hooks/hooks.json"):
            with self.subTest(name=name):
                m = {**self.members, name:b"restricted"}
                self.assertIn("unexpected or missing file", preflight(m))

    def test_additional_server_or_insecure_url(self):
        for value in ({"mcpServers": {"other": {"type": "http", "url": BASE}}},
                      {"mcpServers": {"finder-for-zenodo": {"type": "http", "url": "http://localhost/mcp"}}}):
            self.members[CONFIG] = json.dumps(value).encode()
            self.assertIn("remote-only exact MCP config", preflight(self.members))

    def test_script_and_download_example(self):
        self.members["README.md"] = b"#!/bin/sh\n" + self.members["README.md"] + b"\ncurl example.invalid\n"
        self.assertIn("script or binary", preflight(self.members))
        self.assertIn("download or execution example", preflight(self.members))

    def test_duplicate_json(self):
        self.members[CONFIG] = b'{"mcpServers":{},"mcpServers":{}}'
        self.assertIn("MCP JSON", preflight(self.members))

    def test_oversize_member(self):
        self.members["README.md"] += b"x" * (1024 * 1024)
        self.assertIn("size", preflight(self.members))

    def test_truncated_icon(self):
        self.members[ICON] = self.members[ICON][:-1]
        self.assertIn("invalid icon", preflight(self.members))

    def test_missing_skill(self):
        del self.members[GUIDE]
        self.assertIn("skill/tool mapping", preflight(self.members))

    def test_archive_path_traversal(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("../runtime.py", "bad")
        with self.assertRaises(ValueError):
            archive_members(out.getvalue())

    def test_archive_symlink(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            info = zipfile.ZipInfo("runtime.py")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(info, "file")
        with self.assertRaises(ValueError):
            archive_members(out.getvalue())

    def test_zip_roundtrip(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, raw in sorted(self.members.items()):
                z.writestr(name, raw)
        unpacked = archive_members(buf.getvalue())
        self.assertEqual(unpacked, self.members)
        self.assertEqual(preflight(unpacked), [])

if __name__ == "__main__":
    unittest.main()
