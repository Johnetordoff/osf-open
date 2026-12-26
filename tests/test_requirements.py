"""The requirements check has to notice each kind of mistake. No network."""
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import check_requirements as check

ROOT = Path(__file__).resolve().parents[1]
# Any server that answers with fixed text.
SERVER = "import sys\nsys.stdin.read()\nprint({0!r})\nprint({1!r})\n"
TOOL = {"name": "gsk_search", "title": "Search", "description": "Finds studies.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True},
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "Public words."}}}}


def swap(name, *pairs):
    """Change text in one file of the plugin."""
    def change(folder):
        text = (folder / name).read_text(encoding="utf-8")
        for old, new in pairs:
            assert old in text, old
            text = text.replace(old, new)
        (folder / name).write_text(text, encoding="utf-8")
    return change


def add(name, data):
    return lambda folder: (folder / name).write_bytes(data)


def remove(name):
    return lambda folder: (folder / name).unlink()


def serve(version=None, **changes):
    """Replace the server with one that reports this version and a tool with these changes."""
    def change(folder):
        version_here = json.loads((folder / "plugin.json").read_text(encoding="utf-8"))["version"]
        tool = {k: v for k, v in {**TOOL, **changes}.items() if v is not None}
        replies = ({"id": 1, "result": {"serverInfo": {"version": version or version_here}}}, {"id": 2, "result": {"tools": [tool]}})
        (folder / "runtime.py").write_text(SERVER.format(*map(json.dumps, replies)), encoding="utf-8")
    return change


README, CLAUDE = "README.md", ".claude-plugin/plugin.json"
MISTAKES = {
    "plugins/finder-for-gsk": (
        ("no guide", remove(README)),
        ("does not start with the name", swap(README, ("# Finder for", "# The Finder for"))),
        ("fewer than three examples", swap(README, ("\n> ", "\n"))),
        ("when something goes wrong", swap(README, ("## If something goes wrong", "## Other"))),
        ("no privacy link", swap(README, ("PRIVACY.md", "OTHER.md"))),
        ("no install command", swap(README, ("plugin install finder-for-gsk", "plugin install another"))),
        ("statement of independence", swap(README, ("We are independent", "We are part"))),
        ("where the plugin works", swap(README, ("Claude chat and phones can't run", "Nothing can stop"))),
        ("which the plugin does not have", swap(README, ("](LICENSE)", "](COPYING)"))),
        ("does not name the tool gsk_record", swap(README, ("`gsk_record`", "the other tool"))),
        ("HTML image", swap(README, ("## Install", '<img src="x.png">\n\n## Install'))),
        ("manifest has no supportUrl", swap(CLAUDE, ('"supportUrl"', '"support"'))),
        ("names no icon that exists", remove(".claude-plugin/icon.png")),
        ("manifests disagree about the version", swap("plugin.json", ('"version": "', '"version": "9.'))),
        ("no LICENSE", remove("LICENSE")),
        ("needs Node.js", add("extra.mjs", b"")),
        ("is not a text file or an image", add("data.gz", b"")),
        ("larger than 256 KiB", add("data.json", b" " * 300_000)),
        ("private address, path or key", add("notes.txt", b"write to somebody@gmail.com")),
        ("does not say when to use it", swap("skills/finder-for-gsk/SKILL.md", ("description: ", "description: Finds things.\nabout: "))),
        ("server does not start", add("runtime.py", b"raise SystemExit(1)")),
        ("server says version 0.0.9", serve("0.0.9")),
        ("has no title or description", serve(title=None)),
        ("is not marked read-only", serve(annotations={**TOOL["annotations"], "readOnlyHint": False})),
        ("does not say whether it changes anything", serve(annotations={})),
        ("does not describe its input query", serve(inputSchema={"type": "object", "properties": {"query": {"type": "string"}}})),
        ("is not a valid tool name", serve(name="gsk search"))),
    "plugins/finder-for-zenodo": (
        ("subtitle is missing or longer", swap("plugin.json", ('"shortDescription": "', '"shortDescription": "A much longer subtitle than fits '))),
        ("listing has no support link", swap("plugin.json", ('"supportURL"', '"support"')))),
    "plugins/r1-universities": (("where the plugin works", swap(README, ("Connectors tab", "settings"))),)}


class Requirements(TestCase):
    def faults(self, home, change=lambda folder: None):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "plugin"
            shutil.copytree(ROOT / home, folder, ignore=shutil.ignore_patterns("__pycache__"))
            change(folder)
            return check.faults(check.Plugin(folder, home))

    def test_each_mistake_is_noticed(self):
        for home, mistakes in MISTAKES.items():
            self.assertEqual(self.faults(home), [])
            for expected, change in mistakes:
                with self.subTest(plugin=home, mistake=expected):
                    self.assertTrue([f for f in self.faults(home, change) if expected in f])

    def test_a_long_server_key_keeps_tools_out_of_claude(self):
        """The mistake that gave ETH Zurich's and CERN's plugins no tools."""
        def change(folder):
            path = folder / ".mcp.json"
            (config,) = json.loads(path.read_text())["mcpServers"].values()
            path.write_text(json.dumps({"mcpServers": {"finder-for-" + "x" * 90: config}}))
        self.assertTrue([f for f in self.faults("plugins/finder-for-gsk", change) if "longer than 128" in f])

    def test_a_catalog_that_differs_is_noticed(self):
        plugin = check.Plugin(ROOT / "plugins/finder-for-gsk", "plugins/finder-for-gsk")
        self.assertEqual(check.faults(plugin), [])
        entry = next(e for e in check.CATALOGS[check.CLAUDE] if e["name"] == plugin.name)
        for change, expected in (({"version": "9.9.9"}, "disagree about the version"), ({"source": "./plugins/other"}, "another folder")):
            with self.subTest(expected), patch.dict(entry, change):
                self.assertTrue([f for f in check.faults(plugin) if expected in f])
        with patch.dict(check.CATALOGS, {check.CLAUDE: []}):
            self.assertIn("the catalog does not list it once", check.faults(plugin))

    def test_only_the_scripted_edition_is_in_the_marketplace(self):
        editions = {p.home: p for p in check.packaged() if p.name == "open-scholarship-finders"}
        self.assertEqual(set(editions), {check.DIRECTORY, check.SCRIPTED})
        for plugin in editions.values():
            self.assertEqual(check.faults(plugin), [])
        self.assertNotIn("icon is not approved", list(check.waiting(editions[check.DIRECTORY], set())))
        def add_artwork(folder):
            shutil.copy(ROOT / check.SCRIPTED / ".claude-plugin/icon.png", folder / ".claude-plugin/icon.png")
        self.assertTrue(any("icon.png" in fault for fault in self.faults(check.DIRECTORY, add_artwork)))
        entry = next(e for e in check.CATALOGS[check.CLAUDE] if e["name"] == "open-scholarship-finders")
        with patch.dict(entry, source="./" + check.DIRECTORY):
            self.assertIn("the directory edition is listed in a marketplace", check.faults(editions[check.DIRECTORY]))
            self.assertIn("the catalog leads to another folder", check.faults(editions[check.SCRIPTED]))

    def test_a_change_needs_a_new_version(self):
        plugin = check.Plugin(ROOT / "plugins/finder-for-gsk", "plugins/finder-for-gsk")
        for version, expected in ((plugin.meta["version"], [plugin]), ("0.0.1", [])):
            def git(*args, old=version):
                return json.dumps({"version": old}) if args[0] == "show" else "plugins/finder-for-gsk/README.md\n" * (args[0] == "diff")
            with self.subTest(version), patch.object(check, "git", git):
                self.assertEqual(list(check.same_version([plugin], "main")), expected)
        with patch.object(check, "git", lambda *args: "plugins/finder-for-gskx/README.md\n"):
            self.assertEqual(list(check.same_version([plugin], "main")), [])

    def test_what_waits_for_a_person_is_listed_and_not_called_missing(self):
        folder = ROOT / "plugins/finder-for-gsk"
        self.assertEqual(list(check.waiting(check.Plugin(folder, "plugins/finder-for-gsk"), set())),
                         ["no live check that can be repeated"])
        # A test build does not hold up the released plugin of the same name.
        self.assertEqual(list(check.waiting(check.Plugin(folder, "institutional-finders"), set())), [])
        self.assertIn("finder-for-gsk", check.checked_live())
        for name, measured in ("r1-universities", False), ("study-ledger-claude", True):
            plugin = check.Plugin(ROOT / "plugins" / name, "plugins/" + name)
            self.assertEqual(any("no measured route" in item for item in check.waiting(plugin, set())), not measured)

    def test_an_icon_is_approved_for_one_product_and_one_exact_image(self):
        with TemporaryDirectory() as tmp:
            folder = shutil.copytree(ROOT / "plugins/finder-for-gsk", Path(tmp) / "plugin")
            plugin = check.Plugin(folder, "plugins/finder-for-gsk")
            self.assertNotIn("icon is not approved", list(check.waiting(plugin, set())))
            # Monell's icon is approved too, but only for Monell.
            shutil.copy(ROOT / "plugins/finder-for-monell/.claude-plugin/icon.png", folder / ".claude-plugin/icon.png")
            self.assertIn("icon is not approved", list(check.waiting(plugin, set())))
