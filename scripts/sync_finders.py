"""Keep each Finder independently installable with deterministic, byte-identical modules."""
import argparse

from repository_finders import EVIDENCE_FINDERS, ROOT

SOURCE = ROOT / "scripts" / "finders"
SKILLS = ROOT / "plugins/claude-skills"
CORE = ("finder_core.py", "finder_text.py")
LOOKUP = (*CORE, "lookup.py")
SOURCE_MODULES = {
    "chop-dataverse": LOOKUP, "monell": LOOKUP, "msk-cbioportal": LOOKUP, "uc-berkeley-research-data": LOOKUP,
    "wistar": LOOKUP,
    "gsk": (*LOOKUP, "clinicaltrials.py"), "regeneron": (*LOOKUP, "clinicaltrials.py"),
    "internet-archive": CORE,
}
# A skill script that several Claude packages ship: the file to edit, then the skills with a copy.
COURTS = "skills/court-source-directory/scripts"
SKILL_SCRIPTS = (
    ("court-atlas/" + COURTS, ("court_finder.py",), (
        "finder-for-us-federal-courts/" + COURTS, "finder-for-us-state-courts/" + COURTS,
        "finder-for-us-specialty-courts/" + COURTS, "finder-for-us-court-federal-scotus/" + COURTS,
        "finder-for-us-court-govinfo-ca2/" + COURTS)),
    ("finder-for-missing-data-code/skills/check-materials/scripts", ("records.py", "run.py"), (
        "finder-for-reuse-rights/skills/review-rights/scripts", "finder-for-study-families/skills/trace-studies/scripts")),
    ("finder-for-retractions/skills/check-notices/scripts", ("check.py",), (
        "methodical-paper-review/skills/review-published-paper/scripts",)),
)
# The batch report of Study Ledger Review and the OSF client that it uses.
REPORT = ("review/review.py", "review/screening.py", "review/records.py", "review/report.py", "osf_api.py")


def copies():
    """Yield every shared file with one place that ships an identical copy."""
    for edition in ("claude-code", "codex"):
        for name in REPORT:
            yield ROOT / "study-ledger" / name, ROOT / f"plugins/study-ledger-review-{edition}/review" / name.split("/")[-1]
    shipped = {**{p: CORE for p in EVIDENCE_FINDERS}, **SOURCE_MODULES}
    for provider, names in shipped.items():
        for name in names:
            yield SOURCE / name, ROOT / "plugins" / ("finder-for-" + provider) / "scripts" / name
    for first, names, others in SKILL_SCRIPTS:
        for folder in others:
            for name in names:
                yield SKILLS / first / name, SKILLS / folder / name


def sync(*, check):
    stale = []
    for original, target in copies():
        source, folder = original.read_bytes(), target.parent
        if target.is_symlink() or not target.resolve().is_relative_to(folder.resolve()):
            raise ValueError("Expected a portable module in " + str(folder))
        if target.is_file() and target.read_bytes() == source:
            continue
        if check:
            stale.append(str(target.relative_to(ROOT)))
        else:
            target.write_bytes(source)
    if stale:
        raise SystemExit("Run python3 -B scripts/sync_finders.py to update " + ", ".join(stale))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing")
    sync(check=parser.parse_args().check)
