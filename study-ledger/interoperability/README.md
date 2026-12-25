# Study Ledger interoperability (development)

Local-first, independent integrations. No vendor endorsement. All adapters are planned; the registry is not proof of compatibility. Preserve originals, require explicit authorization for writes, never send private files to remote services by default. No paid dependencies. Existing public MCP remains read-only.

| Preferred | Migration source | Candidate formats | Acceptance |
|---|---|---|---|
| Zotero | EndNote | ris, bib | Citation round-trip preserves DOI, authors and Unicode |
| Logseq | Roam Research | md, json | Preserve links and report unsupported block references |
| LibreOffice | Microsoft Office | odt, ods, odp, docx, xlsx, pptx | Compare document content and flag layout losses |
| Stirling PDF | Adobe Acrobat Pro | pdf | Preserve originals; verify page counts and flag signatures |
| Excalidraw | Miro | excalidraw, svg, pdf | Preserve editable elements where supported; flag flattened exports |
| Typst | Overleaf Pro | typ, tex, bib, pdf | Compile synthetic manuscripts and report unsupported LaTeX |

Formats are family-level candidates, not verified support by both products. Miro exports may be flattened; Typst is not a drop-in LaTeX compiler. Verify product/version capabilities and licensing before implementing adapters. Use synthetic fixtures, record losses, checksums and provenance, preserve offline operation and require review before publication. Local registry command: python3 registry.py. Tests: python3 -m unittest discover -s . -p 'test_*.py'.
