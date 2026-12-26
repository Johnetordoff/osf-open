# Finder icon release standard: green and silver owl

Owner-approved 2026-12-20. Applies to every current and future Finder, across native App-backed and packaged editions.

- The shared simplified owl/open-book mark is forest green `#175C43` and silver `#BFC8CB`. Use the canonical master in this directory.
- `owl-512.png` is that master at 512 × 512, the size that listings need. It is for products with no motif of their own.
- Give the mark and the individual repository's existing independent research motif approximately equal visual weight. Use a compact square icon with readable silhouettes; preserve provider-specific colors or identifying accents and keep the original repository identity recognizable. Do not use restricted institutional seals or imply endorsement.
- Maintain both 512×512 PNG icon variants; an opaque ivory tile can work on both UI themes. Store approved per-Finder assets in `marketing/finder-logos/<finder-slug>/icon.png` and `icon-dark.png`. Record the exact SHA-256 of each reviewed PNG in `approved.json`.
- Before a package ships run `python3 marketing/finder-logos/check.py path/to/finder-package`. A missing or mismatched approval is a release blocker, not an instruction to reuse generic art. A draft package can still be built for offline functional QA but cannot be listed as branded or released.
- For App-backed plugins, use the authorized presentation editor; verify the actual displayed icon after update and record the plugin ID, version, theme, and receipt. Package or source changes do not prove a native icon update. Preserve app bindings, tool behavior, existing release history, and audience.
- No paid services, no duplicate apps, and no change to research/telemetry gates. Current source assets are reusable across corresponding paired native and packaged editions when authorized. The approval registry records source assets only, not public directory status.

## Claude plugin icons

`icons.tsv` gives each Claude plugin a symbol, two colors and a short name. `python3 scripts/claude_icons.py` combines them with a vector owl traced from `master.png`, writes the SVG to `svg/`, and renders the 512×512 PNG that Claude's plugin directory accepts to the plugin's `.claude-plugin/icon.png`. Icons under `approved` in `approved.json` are reused unchanged and have no row in `icons.tsv`. Symbols are independent subject or place motifs, never university seals, logos or mascots.

John Tordoff requested this set on 23 December 2026. On 24 December 2026 he approved the 13 for the Finders in the [OpenAI handoff](../../university/OPENAI-HANDOFF.md), which are now in `approved.json`. Later that day he approved the 7 for the [direct R1 Finders](../../plugins/r1-direct/README.md), which are there too. That list still governs the ChatGPT and portable packages.

On 26 December 2026 he approved the other 331 icons that the plugins carried, from a page that showed each one. They are under `approved_in_plugins`, by product and by path in the plugin's folder. Each approval is for one exact image, so a changed icon needs a new approval.

Two points are still open for eight of the 331: the ChatGPT icons of the Dryad, Figshare, Harvard Dataverse, Mendeley Data, PANGAEA and Zenodo Finders, and the icons of OSF Open and Study Ledger.

- They have the earlier arch and book, without the owl. He approved them as shown, but the [brand catalog](../BRAND-CATALOG.md) calls that design draft-only, and `check.py` still refuses it for Finders.
- The page did not show their dark versions, so those are not approved.

Letter outlines in `letters.json` come from Inter Bold ([SIL Open Font License 1.1](https://openfontlicense.org)).
