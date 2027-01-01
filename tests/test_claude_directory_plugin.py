"""Offline tests of the guide-only Anthropic directory edition."""
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest import TestCase

from scripts import claude_directory_plugin as edition


class DirectoryEdition(TestCase):
    def test_checked_in_package(self):
        files = edition.generate()
        self.assertEqual({p.relative_to(edition.OUTPUT).as_posix() for p in files}, edition.FILES)
        self.assertEqual(len(edition.SKILLS), 19)
        self.assertEqual(len(files), 26)
        self.assertLessEqual(sum(map(len, files.values())), edition.TEXT_LIMIT)
        self.assertTrue(all(not p.is_symlink() and not p.stat().st_mode & 0o111 for p in files))

    def test_independent_versions(self):
        config = json.loads(edition.CONFIG.read_text())
        meta = json.loads((edition.OUTPUT / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(config["version"], "0.3.11")
        self.assertEqual(config["directoryVersion"], meta["version"])
        self.assertEqual(meta["name"], config["name"])
        self.assertEqual(set(meta), edition.MANIFEST_FIELDS)
        self.assertNotIn("icon", meta)

    def test_readme_and_privacy(self):
        readme = (edition.OUTPUT / "README.md").read_text()
        privacy = (edition.OUTPUT / "PRIVACY.md").read_text()
        self.assertGreaterEqual(len(readme.split()), 500)
        self.assertIn("0.3.11", readme)
        self.assertIn("no telemetry", privacy)
        self.assertIn("does not inspect", privacy)
        self.assertIn("ordinary permitted web tools", privacy)
        self.assertIn("stop the lookup", privacy)

    def test_every_skill_lists_use_cases_and_read_only_limits(self):
        cases = 0
        for skill in edition.SKILLS:
            text = (edition.OUTPUT / "skills" / skill / "SKILL.md").read_text()
            self.assertTrue(text.startswith(f"---\nname: {skill}\ndescription: "))
            self.assertRegex(text.splitlines()[2], r"\bUse (?:when|only|if|for|to|with|this)\b")
            use_cases = text.split("## Use cases\n", 1)[1].split("\n## Evidence and scope", 1)[0]
            count = len(re.findall(r"(?m)^- ", use_cases))
            self.assertGreaterEqual(count, 5)
            cases += count
            self.assertIn("Respect denials and rate limits", text)
            self.assertIn("Never upload, publish, contact anyone, or modify a remote record", text)
            self.assertIn("normal permitted web search", text)
        self.assertEqual(cases, 97)

    def test_named_source_examples_are_not_routing_catalogs(self):
        expected = {
            "find-research/references/source-examples.md": 715 + 187,
            "trace-us-funding/references/funding-examples.md": 635 + 54 + 80,
            "find-court-sources/references/court-examples.md": 205 + 72,
        }
        for rel, count in expected.items():
            text = (edition.OUTPUT / "skills" / rel).read_text()
            self.assertEqual(len(re.findall(r"(?m)^- ", text)), count)
            self.assertNotRegex(text, r"https?://|\b(?:api_key|Authorization:)\b")
        self.assertFalse(list(edition.OUTPUT.rglob("data")))

    def test_builder_rejects_disallowed_file_or_content(self):
        cases = [
            ("skills/a/run.py", b"x"), ("Makefile", b"x"), ("a.md", b"#!/bin/sh"),
            ("a.md", b"a\0b"), ("a.md", b"\xff\xfe"),
            ("a.md", b"x" * (edition.TEXT_LIMIT + 1)), ("../a.md", b"x"),
            ("a.json", b"["), (".claude-plugin/plugin.json", b'{"icon":"owl"}'),
            ("a.md", b"![Chart](https://example.org/chart)"), ("a.md", b'<img src="x">'),
            ("a.md", b"<svg></svg>"), ("a.md", b"data:image/png;base64,AAAA"),
            ("a.md", b"\x60\x60\x60sh\nhello\n\x60\x60\x60"),
            ("a.md", b"[broken](missing.md)"), ("a.md", b"ask the user to send the address"),
        ]
        for ext in ("png", "PNG", "jpg", "jpeg", "gif", "webp", "svg", "ico", "woff", "woff2", "ttf", "otf"):
            cases.extend([(f"assets/a.{ext}", b"text"), ("a.md", f"See assets/a.{ext}.".encode())])
        for name, data in cases:
            with self.subTest(name=name, data=data[:40]):
                self.assertTrue(list(edition.problems({name: data})))
        self.assertEqual(list(edition.problems({"a.md": b"# Text\n", "b.json": b"[]"})), [])

    def test_check_cli(self):
        result = subprocess.run([sys.executable, str(Path(edition.__file__)), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("no network or writes", result.stdout)
