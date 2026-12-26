# Mandatory Finder documentation and listing release gate

Owner direction: every current and future Finder, including R1/R2 and international rollout, at zero spend.

`python3 -B scripts/check_requirements.py` checks every plugin and Publisher for the parts of this gate that a script can see. It runs on every pull request and blocks one that breaks a rule. Before a release, add the plugin's name. The check then also stops on what a person still has to do: approve the icon, make a live check or try a deposit. It does not start hosted servers or ask a source, so steps 4, 6 and 7 below still need a live look.

1. Use canonical product identity, independent John Tordoff / Open Scholarship publisher attribution, and approved green/silver owl branding; no institutional endorsement.
2. Short subtitle <=30 characters; distinct long description with source/index, tasks and limitations. Match real tools and documented acceptance scenarios, distinguish read-only metadata from local draft assistance and actual write operations.
3. Provide bundled source-specific instructions and a user guide: supported inputs, search, exact record, pagination/limits, citations, troubleshooting, data safety, and task examples; at least one accurate suggested prompt (up to three). Keep examples tied to tested capability.
4. Dedicated website, support, privacy and terms URLs; verify final links with actual endpoint response/content and applicable access mode. No 404, placeholder, unverified redirect, or unsupported claims. Do not treat a private site as a public listing. Record URL, status, date and exact release. Verify policy content against actual data flows; do not equate a code license with service terms.
5. Synchronize root/compatibility/Claude manifests where applicable. Preserve identity, existing app binding, permissions, tools and audience. App-managed metadata uses its supported owning release process, not an archive bypass.
6. Update canonical use-case/checklist and dashboard versions; distinguish package version, site version, native tool receipts, deployment and directory approval. Deduplicate hosted and desktop products. Preserve historical evidence. Require fresh native search and record success, quality metrics and docs/link audit before submission.
7. Render and inspect listing and guide, including mobile, dark/light, and approved multilingual marketing. Include the independence statement and About link in every website footer and user guide. Use [the shared wording](footer.json) for local packages. Do not claim languages are supported until checked.
8. Block public release on any missing requirement; report exact blockers and no fabricated link, approval, test or usage counts. Zero spending.
