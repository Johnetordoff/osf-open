"""Check every plugin and Publisher against its written requirements. No network.

    python3 -B scripts/check_requirements.py            every plugin here and every one that a build script makes
    python3 -B scripts/check_requirements.py NAME ...   before a release: also stops on what still waits for a person

The requirements are docs/finders/RELEASE-GATE.md, analytics/RELEASE_GATE.md, the rules of Anthropic's plugin directory and
Claude's limits. Each function below holds one group of them. Hosted servers can't be started here, so analytics/finder_smoke.py checks those live.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

if __package__:
    from .listing import FOOTER, MAX_TOOL_NAME, PRIVACY, REPO, ROOT, SUPPORT, TERMS, tool_name
    from .r1_direct import names as direct_names
else:
    from listing import FOOTER, MAX_TOOL_NAME, PRIVACY, REPO, ROOT, SUPPORT, TERMS, tool_name
    from r1_direct import names as direct_names

CLAUDE, PORTABLE = ".claude-plugin/plugin.json", "plugin.json"
DIRECTORY = "plugins/open-scholarship-finders"
SCRIPTED = "claude/open-scholarship-finders-scripts"
CATALOGS = {manifest: json.loads((ROOT / path).read_text(encoding="utf-8"))["plugins"] for manifest, path in (
    (CLAUDE, ".claude-plugin/marketplace.json"), (PORTABLE, ".agents/plugins/marketplace.json"))}
# Plugins that a script builds on request: the script, with its option for the output folder. university/build.py is not here,
# because r1_repositories.py and claude_ports.py package what it makes.
BUILDS = {"publishers/build.py": "--out", "publishers/r1/build.py": "--output", "r1/build.py": "--output",
          "institutional-finders/build.py": None, "european-finders/build.py": None}
IMAGES, TEXTS = (".png", ".svg"), (".md", ".json", ".py", ".txt", ".csv", ".tsv", "")
MANIFEST = ("displayName", "version", "description", "author", "license", "repository", "homepage", "documentationUrl",
            "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl", "icon")
LINKS = {"supportURL": "support", "privacyPolicyURL": "privacy", "termsOfServiceURL": "terms", "websiteURL": "website"}
# Hosted plugins connect through this service, which counts calls for each AI app.
GATEWAY = "https://open-scholarship-analytics.john-e-tordoff.workers.dev/"
# Where a plugin works depends on what it is made of. The guide has to say so.
PLACE = {"local": "Claude chat and phones can't run", "hosted": "Connectors tab", "skill": "Claude chat"}
CALLS = "".join(json.dumps({"jsonrpc": "2.0", **call}) + "\n" for call in (
    {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                                 "clientInfo": {"name": "requirements", "version": "1"}}},
    {"id": 2, "method": "tools/list"}))


def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


class Plugin:
    """One plugin folder. home is where its source is in the repository."""

    def __init__(self, folder, home):
        self.folder, self.home = folder, home
        self.claude, self.portable = read(folder / CLAUDE), read(folder / PORTABLE)
        self.meta = self.claude or self.portable
        self.name = self.meta["name"]
        self.listing = self.portable.get("extensions", {}).get("com.openai", {}).get("interface", {})
        self.title = self.claude.get("displayName") or self.listing.get("displayName", "")
        self.publisher = self.name.startswith("publisher-for-")
        self.packaged = folder.is_relative_to(ROOT)
        self.built_on_request = not (home.startswith("plugins/") or home == SCRIPTED)
        self.servers = read(folder / ".mcp.json") or read(folder / "mcp.json")
        self.servers = self.servers.get("mcpServers", self.servers)

    @cached_property
    def files(self):
        return [p for p in sorted(self.folder.rglob("*")) if (p.is_file() or p.is_symlink()) and "__pycache__" not in p.parts]

    @cached_property
    def guide(self):
        path = self.folder / "README.md"
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    @cached_property
    def skills(self):
        return {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(self.folder.glob("skills/*/SKILL.md"))}

    @cached_property
    def tools(self):
        """What each local server says about itself and its tools, by the server's name in the settings."""
        found = {}
        for key, config in self.servers.items():
            if "command" in config:
                args = [re.sub(r"\$\{(?:CLAUDE_)?PLUGIN_ROOT\}", str(self.folder), a) for a in config.get("args", ())]
                command = sys.executable if config["command"] == "python3" else config["command"]
                done = subprocess.run([command, "-B", *args], input=CALLS, capture_output=True, encoding="utf-8", timeout=60,
                                      cwd=self.folder)
                replies = {r.get("id"): r.get("result", {}) for r in map(json.loads, done.stdout.splitlines())}
                found[key] = replies.get(1, {}).get("serverInfo", {}), replies.get(2, {}).get("tools", [])
        return found


def guide(plugin):
    """A person can install it, try it, fix it and see its limits from the guide alone."""
    text = plugin.guide
    if not text:
        yield "no guide (README.md)"
        return
    if not text.startswith(f"# {plugin.title}\n"):
        yield f"guide does not start with the name “{plugin.title}”"
    if len(text.split()) < 40:
        yield "guide is shorter than 40 words"
    if "\n## Install\n" not in text:
        yield "guide does not say how to install the plugin"
    if plugin.home == DIRECTORY:
        if "Anthropic's plugin directory" not in text.partition("\n## Install\n")[2].partition("\n## ")[0]:
            yield "guide has no directory install instructions"
    elif (plugin.packaged or plugin.claude) and not re.search(rf"(?:claude plugin install|codex plugin add) {re.escape(plugin.name)}(?:@|\s)", text):
        yield "guide has no install command for this plugin"
    if len(set(re.findall(r"(?m)^> (.+)", text))) < 3:
        yield "guide has fewer than three examples to try"
    if not re.search(r"(?m)^## If something (?:goes wrong|does not work)\n\n\| What you see \| What to do \|", text):
        yield "guide does not say what to do when something goes wrong"
    if plugin.claude:
        kind = "local" if plugin.tools else "hosted" if plugin.servers else "skill"
        # A plugin whose skill works without its server is not limited to the computer.
        place = "Claude's web fetch or web search" if plugin.home == DIRECTORY else PLACE[kind]
        if place not in text and not (kind == "local" and "It works in Claude chat" in text):
            yield "guide does not say where the plugin works"
    for link, name in (PRIVACY, "privacy"), (TERMS, "terms"), (SUPPORT, "support"):
        if f"]({link})" not in text:
            yield f"guide has no {name} link"
    if FOOTER not in text.rpartition("\n---\n")[2]:
        yield "guide does not end with the statement of independence"
    if "<img" in text:
        yield "guide has an HTML image, which the directory holds for a reviewer"
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        path = link.removeprefix(f"{REPO}/blob/main/").removeprefix(f"{REPO}/tree/main/").split("#")[0]
        if not link.startswith(("https://", "#")) and not (plugin.folder / path).exists():
            yield f"guide links to {link}, which the plugin does not have"
        if path != link and link.startswith(REPO) and not (ROOT / path).exists():
            yield f"guide links to {link}, which does not exist"
    for _, tools in plugin.tools.values():
        for tool in tools:
            if f"`{tool['name']}`" not in text:
                yield f"guide does not name the tool {tool['name']}"


def manifest(plugin):
    """Claude's manifest is complete, its links lead to this plugin, and every copy of a detail agrees."""
    if plugin.claude:
        for field in MANIFEST:
            if field == "icon" and plugin.home == DIRECTORY:
                continue
            if not plugin.claude.get(field):
                yield f"manifest has no {field}"
        for field, link in ("privacyPolicyUrl", PRIVACY), ("termsOfServiceUrl", TERMS), ("supportUrl", SUPPORT):
            if plugin.claude.get(field) not in (None, link):
                yield f"manifest has another {field}"
        page = plugin.claude.get("documentationUrl", "").removeprefix(f"{REPO}/tree/main/")
        if page != plugin.home:
            yield "manifest's documentationUrl does not lead to this plugin"
        if plugin.home == DIRECTORY:
            if "icon" in plugin.claude:
                yield "the directory edition must not name an icon"
        elif not plugin.claude.get("icon") or not (plugin.folder / plugin.claude["icon"]).is_file():
            yield "manifest names no icon that exists"
    for other in (plugin.portable, read(plugin.folder / ".codex-plugin/plugin.json")):
        for field in ("name", "version", "description"):
            if other and other.get(field) != plugin.meta.get(field):
                yield f"manifests disagree about the {field}"
    for info, _ in plugin.tools.values():
        if info.get("version") != plugin.meta.get("version"):
            yield f"server says version {info.get('version')}, manifest says {plugin.meta.get('version')}"
    if not plugin.packaged:
        return
    path = "./" + plugin.folder.relative_to(ROOT).as_posix()
    if plugin.home == DIRECTORY:
        # Both editions share a name. Only the edition with scripts belongs in a marketplace.
        for catalog in CATALOGS.values():
            for entry in catalog:
                source = entry["source"]
                if path == (source if isinstance(source, str) else source.get("path")):
                    yield "the directory edition is listed in a marketplace"
        return
    listed = [e for e in CATALOGS[CLAUDE if plugin.claude else PORTABLE] if e["name"] == plugin.name]
    if len(listed) != 1:
        yield "the catalog does not list it once"
    for entry in listed:
        source = entry["source"]
        if path != (source if isinstance(source, str) else source.get("path", path)):
            yield "the catalog leads to another folder"
        for field in ("version", "description", "displayName") if plugin.claude else ():
            if entry.get(field) != plugin.claude.get(field):
                yield f"the catalog and the manifest disagree about the {field}"


def listing(plugin):
    """The ChatGPT and Codex listing. Many Claude plugins are not offered there and only keep their server's name in that file."""
    ui = plugin.listing
    if not plugin.built_on_request and "./" + plugin.home not in {e["source"]["path"] for e in CATALOGS[PORTABLE]}:
        return
    if not 0 < len(ui.get("shortDescription", "")) <= 30:
        yield "subtitle is missing or longer than 30 characters"
    if len(ui.get("longDescription", "").split()) < 20:
        yield "long description is missing or too short"
    prompts = ui.get("defaultPrompt") or []
    prompts = [prompts] if isinstance(prompts, str) else prompts
    if not 1 <= len(prompts) <= 3:
        yield "listing needs one to three example prompts"
    for field, name in LINKS.items():
        if not str(ui.get(field, "")).startswith("https://"):
            yield f"listing has no {name} link"
    for field in ("logo", "logoDark", "composerIcon", "composerIconDark"):
        # A build for testing can go without artwork. It then waits for an approved icon.
        if not (plugin.folder / ui[field]).is_file() if ui.get(field) else plugin.packaged:
            yield f"listing names no {field} that exists"


def tools(plugin):
    """Claude and ChatGPT can load every tool, and people can see what it does."""
    for key, (info, found) in plugin.tools.items():
        if not found:
            yield "server does not start or has no tools"
        for tool in found:
            name, hints = tool["name"], tool.get("annotations", {})
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
                yield f"{name} is not a valid tool name"
            if plugin.claude and len(tool_name(plugin.name, key, name)) > MAX_TOOL_NAME:
                yield f"Claude can't load {name}: its full name is longer than {MAX_TOOL_NAME} characters"
            if not (tool.get("title") or hints.get("title")) or not tool.get("description"):
                yield f"{name} has no title or description"
            if any(not isinstance(hints.get(k), bool) for k in ("readOnlyHint", "destructiveHint", "openWorldHint")):
                yield f"{name} does not say whether it changes anything"
            elif not plugin.publisher and (not hints["readOnlyHint"] or hints["destructiveHint"]):
                yield f"{name} is not marked read-only"
            for field, spec in tool["inputSchema"].get("properties", {}).items():
                if not spec.get("description"):
                    yield f"{name} does not describe its input {field}"


def skills(plugin):
    """Claude knows when to use each skill."""
    if not plugin.skills:
        yield "no skill"
    for folder, text in plugin.skills.items():
        head = re.match(r"---\n(.*?)\n---\n", text, re.S)
        head = head[1] if head else ""
        name, about = (re.search(rf"(?m)^{field}: *(.+)", head) for field in ("name", "description"))
        about = about[1].strip("\"'") if about else ""
        if not name or name[1].strip("\"'") != folder:
            yield f"skill {folder} has another name inside"
        if not re.search(r"\bUse (?:when|only|if|for|to|with|this)\b", about):
            yield f"skill {folder} does not say when to use it"
        if len(about) > 1024:
            yield f"skill {folder} has a description of more than 1,024 characters"


def contents(plugin):
    """Only what people need, in a form that the directory can review by itself."""
    if plugin.home == DIRECTORY:
        if __package__:
            from .claude_directory_plugin import problems
        else:
            from claude_directory_plugin import problems
        yield from problems({p.relative_to(plugin.folder).as_posix(): p.read_bytes() for p in plugin.files if not p.is_symlink()})
    if not (plugin.folder / "LICENSE").is_file():
        yield "no LICENSE"
    if len(plugin.files) > 512:
        yield "more than 512 files"
    for path in plugin.files:
        name = path.relative_to(plugin.folder).as_posix()
        if path.is_symlink():
            yield f"{name} is a link"
            continue
        if path.suffix in (".js", ".mjs", ".cjs", ".ts"):
            yield f"{name} needs Node.js"
        elif path.suffix not in (*IMAGES, *TEXTS):
            yield f"{name} is not a text file or an image"
        elif path.suffix not in IMAGES:
            data = path.read_bytes()
            if len(data) > 256 * 1024:
                yield f"{name} is larger than 256 KiB"
            if re.search(rb"[\w.+-]+@(?:gmail|icloud|outlook|yahoo)\.com|/Users/\w|/home/claude|\b(?:ghp|github_pat|sk-ant)[_-]\w{20}", data):
                yield f"{name} holds a private address, path or key"


CHECKS = (guide, manifest, listing, tools, skills, contents)


def faults(plugin):
    return sorted({fault for check in CHECKS for fault in check(plugin)})


def checked_live():
    """The address of every hosted Finder, and the name of every local one, that a live check can call again."""
    sys.path.insert(0, str(ROOT / "analytics"))
    from finder_smoke import catalog
    found = set(direct_names())  # r1-recovery/live_check.py checks these.
    for key, case in catalog().items():
        if case["group"] not in ("manual", "draft"):
            found |= {case.get("url"), "finder-for-" + re.sub("^(?:local|connected)-(?:institution-|eu-)?", "", key),
                      Path(case.get("stdio", [""])[0]).parent.name}
    return found


def waiting(plugin, live):
    """What a person still has to do before a release of this plugin."""
    if plugin.built_on_request and any(entry["name"] == plugin.name for entry in CATALOGS[CLAUDE]):
        return  # A test build of a plugin that is also packaged in the repository.
    registry = read(ROOT / "marketing/finder-logos/approved.json")
    approved = {sha for kind in ("approved", "approved_in_plugins") for sha in registry[kind].get(plugin.name, {}).values()}
    icons = {plugin.claude.get("icon"), plugin.listing.get("logo"), plugin.listing.get("logoDark")} - {None}
    icons = [p.read_bytes() for p in (plugin.folder / icon for icon in icons) if p.is_file()]
    if (not icons and plugin.home != DIRECTORY) or any(hashlib.sha256(data).hexdigest() not in approved for data in icons):
        yield "icon is not approved"
    if any(struct.unpack(">II", data[16:24]) != (512, 512) for data in icons if data.startswith(b"\x89PNG")):
        yield "icon is not 512 × 512"
    addresses = {config["url"] for config in plugin.servers.values() if "url" in config}
    if not all(address.startswith(GATEWAY) for address in addresses):
        yield "no measured route, until the gateway with /finder/ routes is deployed"
    if plugin.publisher:
        yield "no live deposit has been tried and approved"
    elif plugin.name.startswith("finder-for-") and plugin.servers:
        if not live & {plugin.name, *addresses}:
            yield "no live check that can be repeated"


def git(*args):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, encoding="utf-8")
    return done.stdout if done.returncode == 0 else None


def same_version(plugins, base):
    """Plugins that differ from the base while their version does not, so that nobody would get the change."""
    changed = (git("diff", "--name-only", base) + git("ls-files", "--others", "--exclude-standard")).splitlines()
    for plugin in plugins:
        if any(path.startswith(plugin.home + "/") for path in changed):
            old = git("show", f"{base}:{plugin.home}/{CLAUDE if plugin.claude else PORTABLE}")
            if old and json.loads(old)["version"] == plugin.meta["version"]:
                yield plugin


def folders(root):
    """Every plugin folder. Some skills carry a copy of the manifest that their script reads."""
    found = {p.parent.parent if p.parent.name.startswith(".") else p.parent for p in root.rglob(PORTABLE)}
    return sorted(p for p in found if "skills" not in p.relative_to(root).parts)


def packaged():
    """The plugins in this repository."""
    return [Plugin(p, p.relative_to(ROOT).as_posix()) for p in (*folders(ROOT / "plugins"), ROOT / SCRIPTED)]


def built(output):
    """Every plugin that a build script makes, in a new folder."""
    for script, option in BUILDS.items():
        home = script.removesuffix("/build.py")
        target = output / home.replace("/", "-")
        done = subprocess.run([sys.executable, "-B", str(ROOT / script), *filter(None, (option, str(target)))], capture_output=True,
                              encoding="utf-8")
        if done.returncode:
            raise SystemExit(f"{script} failed:\n{done.stderr[-2000:]}")
        for archive in target.glob("*.zip"):
            with ZipFile(archive) as package:
                package.extractall(target / archive.stem)
        yield from (Plugin(p, home) for p in folders(target))


def show(title, found):
    """One line for each requirement, with the plugins that it is about."""
    print(title)
    for what, names in sorted(found.items()):
        print(f"  {what} ({len(names)}): {', '.join(sorted(names)[:8])}{' …' if len(names) > 8 else ''}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", metavar="NAME", help="Plugins that are about to be released")
    parser.add_argument("--base", default="origin/main", help="Compare versions with this commit")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        here, made = packaged(), list(built(Path(folder)))
        plugins = [p for p in (*here, *made) if not args.names or p.name in args.names]
        unknown = set(args.names) - {p.name for p in plugins}
        if unknown:
            raise SystemExit("No such plugin: " + ", ".join(sorted(unknown)))
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(faults, plugins))
        missing, later, live = defaultdict(set), defaultdict(set), checked_live()
        for plugin, found in zip(plugins, results):
            for fault in found:
                missing[fault].add(plugin.name)
            for item in waiting(plugin, live):
                later[item].add(plugin.name)
        hosted = sum(any("url" in c for c in p.servers.values()) for p in plugins)
    compared = git("rev-parse", "--verify", "--quiet", args.base)
    if compared:
        for plugin in same_version([p for p in plugins if p in here], args.base):
            missing["changed without a new version"].add(plugin.name)
    print(f"{len(plugins)} plugins checked: {len(set(plugins) & set(here))} packaged here, {len(set(plugins) & set(made))} made by a build script.")
    if missing:
        show("Missing:", missing)
    else:
        print("Nothing is missing.")
    if later:
        show("Waiting for a person:", later)
    print(f"Not checked here: the tools of {hosted} hosted plugins, and whether a source answers today."
          + ("" if compared else f" Versions were not compared, because {args.base} is not in this checkout."))
    if missing or (args.names and later):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
