"""Links and guide text that every plugin listing shares.

The generators build their manifests and guides from this file. check_requirements.py holds every plugin to it.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/Johnetordoff/osf-open"
PRIVACY = REPO + "/blob/main/docs/finders/PRIVACY.md"
TERMS = REPO + "/blob/main/docs/finders/TERMS.md"
SUPPORT = REPO + "/issues"
FOOTER = json.loads((ROOT / "docs/finders/footer.json").read_text(encoding="utf-8"))["en"]
CASES = ROOT / "analytics/finder_cases"
# Claude never sees a tool with a longer full name. https://code.claude.com/docs/en/errors
MAX_TOOL_NAME = 128

# How a plugin is started decides where it works. https://claude.com/docs/plugins/build
HOSTED = ("It uses a hosted service, so there is nothing else to install and no account or API key. In Claude Code, start a "
          "new session after installing. In Claude chat or Cowork, connect it on the plugin's Connectors tab first.")
LOCAL = ("It runs on your computer, in Claude Code or in Cowork in the Claude desktop app. Claude chat and phones can't run "
         "it. It needs Python 3.12 or newer, with no other packages, and no account or API key. Start a new session after "
         "installing.")

NO_MATCH = ("No matches", "Try fewer or simpler words, or an exact ID. No match does not prove that nothing exists.")
NO_RECORD = ("A record can't be confirmed", "Copy its ID unchanged from a search. It may also be private or outside this source.")
PAUSED = ("Requests are limited or paused", "Wait for the time that the message gives before you ask again.")
OFFLINE = ("The source can't be reached", "Try again later. If it lasts, open the record on the source's own site.")
HOSTED_ROWS = (("The tools are missing", "In Claude chat or Cowork, connect the plugin on its Connectors tab. In Claude Code, "
                                         "start a new session."), NO_MATCH, NO_RECORD, PAUSED, OFFLINE)
LOCAL_ROWS = (("The tools are missing", "Run `python3 --version`. If it shows less than 3.12, update Python. Then start a new "
                                        "session."), NO_MATCH, NO_RECORD, PAUSED, OFFLINE)


def tested():
    """The public record that the live checks look up for each Finder, by server address and by key."""
    found = {}
    for path in sorted(CASES.glob("*.json")):
        for case in json.loads(path.read_text(encoding="utf-8")):
            for key in filter(None, (case.get("url"), case["key"])):
                found.setdefault(key, case)
    return found


def exact_prompt(case, source, place="in"):
    """An example that looks up the record from the live checks, or None where there is none."""
    record, title = case.get("id", ""), case.get("title", "").rstrip(" .:")
    if len(title) > 110:
        title = re.split(r"[:;.] ", title)[0]
    if record and len(record) <= 30:
        return f"Check {record} {place} {source} and cite it."
    return f"Find “{title}” {place} {source} and cite it." if title else None


def claude_links(folder, homepage=None):
    """The links and the icon in a Claude plugin's manifest."""
    page = f"{REPO}/tree/main/{folder}"
    return {"homepage": homepage or page, "documentationUrl": page, "supportUrl": SUPPORT,
            "privacyPolicyUrl": PRIVACY, "termsOfServiceUrl": TERMS, "icon": "./.claude-plugin/icon.png"}


def openai_links(folder):
    """The links in a ChatGPT and Codex listing."""
    return {"websiteURL": f"{REPO}/tree/main/{folder}", "supportURL": SUPPORT,
            "privacyPolicyURL": PRIVACY, "termsOfServiceURL": TERMS}


def tool_name(plugin, server, tool):
    """The full name of a plugin's tool in Claude Code."""
    return f"mcp__plugin_{plugin}_{server}__{tool}"


def server_key(plugin, tools):
    """The plugin's name, or a shorter key where that would make a tool's full name too long for Claude."""
    for key in (plugin, plugin.partition("-for-")[2], tools[0].partition("_")[0]):
        if key and all(len(tool_name(plugin, key, tool)) <= MAX_TOOL_NAME for tool in tools):
            return key
    raise ValueError("Shorten the tool names of " + plugin)


def table(head, rows):
    return "\n".join("| " + " | ".join(cells) + " |" for cells in (head, ["---"] * len(head), *rows))


def trouble(rows):
    """What to do when something goes wrong, and where to ask for help."""
    return ("## If something goes wrong\n\n" + table(("What you see", "What to do"), rows)
            + f"\n\nStill stuck? [Open an issue]({SUPPORT}). Leave out private details.")


def privacy(flow, warning):
    return (f"## Privacy\n\n{flow} {warning} "
            f"[Privacy notice]({PRIVACY}) · [Terms]({TERMS}) · [Support]({SUPPORT}) · [MIT license](LICENSE)")


def install(name, source="Johnetordoff/osf-open", market="osf-open-plugins"):
    return f"```sh\nclaude plugin marketplace add {source}\nclaude plugin install {name}@{market}\n```"


def guide(title, description, name, setup, prompts, sections, rows, flow, commands=None,
          warning="Do not send private or unpublished material."):
    """A plugin's README. Claude's directory shows it on its own, so it holds everything a reader needs.

    commands replaces the install commands of the shared marketplace."""
    if len(prompts) < 3:
        raise ValueError(f"{name} needs three example prompts")
    parts = [f"# {title}", description, "## Install", *filter(None, (install(name) if commands is None else commands, setup)),
             "## Try it", *("> " + p for p in prompts)]
    parts += [f"## {heading}\n\n{text}" for heading, text in sections if text]
    return "\n\n".join([*parts, trouble(rows), privacy(flow, warning), "---", FOOTER]) + "\n"
