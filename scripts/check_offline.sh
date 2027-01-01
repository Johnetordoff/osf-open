#!/usr/bin/env bash
# Run from a source checkout with Python 3.12 and Node 24. No credentials required.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 --version
node --version
python3 -c 'import sys; sys.exit("Python 3.12+ required") if sys.version_info < (3, 12) else None'
node -e 'if (process.versions.node.split(".")[0] !== "24") throw new Error("Use Node 24")'

# Verify both immutable historical downloads and the versioned HTTP clients.
(cd downloads && sha256sum -c SHA256SUMS)
for dir in study-ledger/downloads study-ledger/downloads/0.3.2; do
    (cd "$dir" && sha256sum -c SHA256SUMS && sha256sum -c study-ledger-deepseek.sha256)
done

check_route() {
    python3 -B analytics/check_release_route.py --platform "$@"
}
release=study-ledger/downloads/0.3.2
check_route codex study-ledger/mcp.json
check_route gemini-cli gemini-extension.json
check_route registry study-ledger/releases/0.3.2/server.json
check_route claude-code plugins/study-ledger-claude/.mcp.json "$release/study-ledger-claude-code.zip::.mcp.json"
check_route chatgpt "$release/study-ledger-chatgpt.zip::mcp.json"
check_route claude "$release/study-ledger-claude.zip::.mcp.json"
check_route deepseek "$release/study-ledger-deepseek.zip::study-ledger-deepseek/harness/cordis.patch.yml"

# Build in a scratch directory so failures never replace a developer's local bundle.
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/analytics" "$tmp/study-ledger/chatgpt"
cp analytics/{build,checks,collector,framework,finder-routes,feedback-plugins}.mjs "$tmp/analytics/"
cp study-ledger/chatgpt/{worker,osf,provider-gate}.mjs "$tmp/study-ledger/chatgpt/"
mkdir -p "$tmp/study-ledger/review"
cp study-ledger/review/engine.mjs "$tmp/study-ledger/review/"
node --test study-ledger/review/*.test.mjs
cp study-ledger/tools.json "$tmp/study-ledger/"
(cd "$tmp" && node analytics/build.mjs)
cmp analytics/bundle.mjs "$tmp/analytics/bundle.mjs"

# Each service has its own import root. Keep identically named modules isolated.
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s client_tests
python3 -B -m unittest discover -s analytics
(cd study-ledger && python3 -B -m unittest discover -s tests)
for provider in zenodo international openaire; do
    (cd "addons/$provider" && python3 -B -m unittest discover)
done
node --test chatgpt/worker.test.mjs study-ledger/chatgpt/worker.test.mjs \
    analytics/collector.test.mjs analytics/bundle.test.mjs analytics/plugin-metrics.test.mjs \
    analytics/plugin-feedback.test.mjs analytics/success-evidence.test.mjs analytics/workflow-metrics.test.mjs

# Include locally generated institutional profiles and every science adapter.
python3 -B -m unittest discover -s institutional-finders -p test_candidates.py
(cd addons/science-finders && python3 -B -m unittest discover)
python3 -B scripts/check_finder_collection.py --minimum 50

# Validate the direct, read-only repository plugins without sending requests.
python3 -B scripts/check_finder_privacy.py
python3 -B scripts/check_finders.py

# Direct R1 repository adapters, with made-up records.
python3 -B r1-recovery/test_recovery.py

# Cover documented research, citation, comparison, rate-limit and recovery workflows.
python3 -B scripts/check_finder_workflows.py

# Exercise the hosted sites' request limits against fixtures.
node --test hosted/hosted.test.mjs

# Validate the local university directory and isolated per-repository candidates.
python3 -B -m unittest discover -s university -p "test_*.py"
python3 -B university/check.py

# One affiliation Finder per R1 campus: all 187 offline, no provider calls.
python3 -B -m unittest discover -s r1

# European localization candidates: no provider calls in CI.
python3 -B european-finders/test_runtime.py
python3 -B european-finders/build.py "$tmp/european-candidates"
test "$(find "$tmp/european-candidates" -name plugin.json -type f | wc -l)" -eq 10

# Every plugin and Publisher against its written requirements. Versions are compared with main, where main is here.
python3 -B scripts/check_requirements.py
