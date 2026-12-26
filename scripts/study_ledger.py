"""Package Study Ledger for Claude, and for ChatGPT and Codex, from study-ledger/.

The pinned downloads in study-ledger/downloads keep their own recipe in study-ledger/releases. Both packages use the same
measured server routes as those downloads.
"""
import json

if __package__:
    from .listing import HOSTED, HOSTED_ROWS, REPO, claude_links, guide, install, openai_links, table
    from .package import ROOT, encode, read
    from .repository_finders import marketplace_main
else:
    from listing import HOSTED, HOSTED_ROWS, REPO, claude_links, guide, install, openai_links, table
    from package import ROOT, encode, read
    from repository_finders import marketplace_main

VERSION = "0.3.3"  # Raise it with every change to a guide, a manifest or the skill. The server has its own version.
CLAUDE, CODEX = ROOT / "plugins/study-ledger-claude", ROOT / "plugins/study-ledger-codex"
HOST = "open-scholarship-analytics.john-e-tordoff.workers.dev"
SITE = "https://study-ledger-research.pages.dev/"
SKILL = "skills/review-study/SKILL.md"
PROMPTS = ("Does preprint kqxy8_v1 link to registration h79ws? Compare the dates and cite both records.",
           "Find two public OSF registrations with coastal in the title. Show their links.",
           "List the public files on OSF project ywsdm. Which files have a size available?")
TOOLS = table(("Tool", "What it does"), (
    ("`osf_search`", "Finds public projects, registrations and preprints by words from the title"),
    ("`osf_fetch`", "Reads one public record, with its dates, DOI, study links and registration answers"),
    ("`osf_contributors`", "Lists the people credited on a record, in order"),
    ("`osf_files`", "Lists public files and folders, without opening them"),
    ("`osf_compare`", "Checks whether a preprint links to a registration, compares the dates and screens the wording")))
LIMITS = """- A link and a date do not show that the authors followed their plan. Read the original documents.
- Dates show when records were posted, not when data collection began.
- It reads public OSF records only. It never signs in, opens a file or changes a record.
- Search matches titles, so try other title words if a study is missing.
- Your AI app may charge for its own use. The plugin is free."""
FLOW = ("Your search words and record IDs go to the hosted service on Cloudflare, which asks OSF. The service counts calls and "
        "failures and does not save your searches. No tracking ID is included. "
        f"[Usage counts are optional]({REPO}/blob/main/study-ledger/clients/MEASURED_REMOTE.md).")


def source():
    return json.loads(read("study-ledger/plugin.json"))


def readme(setup, rows, commands):
    return guide("Study Ledger", source()["description"], "study-ledger", setup, PROMPTS, (("Tools", TOOLS), ("Limits", LIMITS)),
                 rows, FLOW, commands=commands).encode()


def claude():
    meta = source()
    manifest = {**{k: meta[k] for k in ("name", "version", "description", "author", "license", "repository")}, "version": VERSION,
                **claude_links("plugins/study-ledger-claude", SITE), "keywords": meta["keywords"],
                "network": {"hosts": [HOST]}, "displayName": "Study Ledger"}
    server = {"mcpServers": {"study-ledger": {"type": "http", "url": f"https://{HOST}/mcp/claude-code"}}}
    files = {".claude-plugin/plugin.json": encode(manifest), ".claude-plugin/icon.png": read("study-ledger/assets/icon.png"),
             ".mcp.json": encode(server), "LICENSE": read("study-ledger/LICENSE"), SKILL: read("study-ledger/" + SKILL),
             "README.md": readme(HOSTED, HOSTED_ROWS, install("study-ledger"))}
    return {CLAUDE / name: data for name, data in files.items()}


def codex():
    meta = {**source(), "version": VERSION}
    ui = meta["extensions"]["com.openai"]["interface"]
    ui.update({**openai_links("plugins/study-ledger-codex"), **{k: v for k, v in ui.items() if k.endswith("URL")}},
              defaultPrompt=list(PROMPTS))
    setup = ("It uses a hosted service, so there is nothing else to install and no account or API key. Start a new session after "
             f"installing. For another client, add `https://{HOST}/mcp/codex` as a remote MCP server without sign-in.")
    rows = (("The tools are missing", "Run `codex mcp list`. If the server is not there, install the plugin again and start a new "
                                      "session."), *HOSTED_ROWS[1:])
    commands = install("study-ledger").replace("claude plugin install", "codex plugin add").replace("claude plugin", "codex plugin")
    files = {"plugin.json": encode(meta), "README.md": readme(setup, rows, commands),
             **{name: read("study-ledger/" + name) for name in ("mcp.json", "LICENSE", "assets/icon.png", "assets/icon-dark.png", SKILL)}}
    return {CODEX / name: data for name, data in files.items()}


def catalog_entry():
    """The entry in Claude's catalog."""
    meta = source()
    return dict(name=meta["name"], description=meta["description"], version=VERSION,
                source="./" + CLAUDE.relative_to(ROOT).as_posix())


def main():
    marketplace_main(__doc__, CLAUDE, claude)
    marketplace_main(__doc__, CODEX, codex)


if __name__ == "__main__":
    main()
