"""Build a new, versioned local beta archive from verified repository source."""
import argparse
import hashlib
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "LICENSE": "LICENSE",
    "institutions.py": "addons/international/institutions.py",
    "zenodo.py": "addons/zenodo/zenodo.py",
    "eu.py": "addons/zenodo/eu.py",
    "openaire.py": "addons/openaire/openaire.py",
}
REFUSAL = 'raise ValueError("PKU public beta access is disabled pending provider confirmation")'


def replace_one(source, before, after):
    if source.count(before) != 1:
        raise ValueError("Review changed institutional source before packaging")
    return source.replace(before, after, 1)


def public_institutions(source):
    # Preserve all current adapters' behavior except the established public PKU
    # gate. Defense-in-depth blocks the transport as well as search/fetch.
    source = replace_one(source, "PKU: published dataset metadata via the institutional Dataverse API.",
                         "PKU: public access disabled pending provider confirmation.")
    source = replace_one(source, "root in (PKU, PKU_FETCH, OA)", "root == OA")
    source = replace_one(source, 'return pku_search(query, size, transport) if provider == "pku" else indexed_search(provider, query, size, transport)',
                         'if provider == "pku":\n        ' + REFUSAL + '\n    return indexed_search(provider, query, size, transport)')
    source = replace_one(source, 'return pku_fetch(identifier, transport) if provider == "pku" else indexed_fetch(provider, identifier, transport)',
                         'if provider == "pku":\n        ' + REFUSAL + '\n    return indexed_fetch(provider, identifier, transport)')
    return source


def archive(output, commit, root=ROOT):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Use the exact verified source commit")
    files = {name: (root / path).read_bytes() for name, path in FILES.items()}
    files["institutions.py"] = public_institutions(files["institutions.py"].decode("utf-8")).encode("utf-8")
    files["README.txt"] = f"""OPEN SCHOLARSHIP FRAMEWORK — INTERNATIONAL RESEARCH CONNECTIONS (BETA)
Source: https://github.com/Johnetordoff/osf-open/tree/{commit}
Independent local read-only Python 3.12+ beta; no credentials, institution endorsement
or remote platform publication. PKU public network access remains disabled.

Extract this archive. Verify SHA256SUMS. Use only short public queries.
python3 openaire.py search "open science" --size 1
python3 openaire.py fetch <returned public OpenAIRE ID>
python3 eu.py search --size 1
python3 eu.py fetch <returned numeric Zenodo ID>
python3 institutions.py utokyo search science
python3 institutions.py utokyo fetch <returned OpenAlex work ID>
python3 institutions.py kyoto search 科学
python3 institutions.py kyoto fetch <returned OpenAlex work ID>

Tokyo and Kyoto use indirect OpenAlex metadata only. Follow the original
record's rights and restrictions; do not harvest content. Do not bypass
429, access restrictions or provider challenges. No private queries,
file downloads or writes. PKU write-status is local guidance only.
This beta is intentionally unmeasured; no analytics ID or query is sent
to Open Scholarship Framework. Feedback: https://osf-open-research.johnetordoff.chatgpt.site/feedback
""".encode()
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(value).hexdigest()}  {name}\n"
                                 for name, value in sorted(files.items())).encode()
    # Never rewrite a historical archive. All inputs are fixed, UTF-8/binary
    # source files, and zip members have stable ordering and metadata.
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for name, value in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, value)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.suffix != ".zip":
        parser.error("Expected new .zip output")
    archive(args.output, args.commit)
    print("Verified source package created:", hashlib.sha256(args.output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
