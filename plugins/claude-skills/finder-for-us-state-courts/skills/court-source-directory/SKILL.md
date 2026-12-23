---
name: court-source-directory
description: "Use when the user wants the official court website or opinion source for a U.S. state, D.C. or a U.S. territory."
---

# Finder for U.S. State Courts

Use the bundled local directory to resolve 56 surveyed court/source scopes. Read `references/guide.md` for what the entries mean. Only use this for research discovery and source routing. It does not execute live search or retrieve court files.

Run from this skill directory using Python 3.10+.

- `python3 scripts/court_finder.py search "Pennsylvania"` (use a place, court name or court code)
- `python3 scripts/court_finder.py lookup "state:pa"` (use the exact ID a search returned)
- `python3 scripts/court_finder.py route "state:pa"` (the source, access note and evidence for one entry)
- `python3 scripts/court_finder.py --language es search "Pennsylvania"` (notices in ar, zh, en, fr, ru or es. Names stay in English)

No guessing court IDs, no access bypass, paid PACER, personal background searches, confidential materials, mass collection, filing, or legal advice. Verify source ownership, public permission and actual opinion status before any further retrieval. Do not claim cited authority is current or binding from a directory entry. Never report a local result as live QA. Keep requests within permitted terms and shared provider holds. No telemetry or persistent queries. Do not retain party profiles. The original source controls. Support: https://github.com/Johnetordoff/osf-open/issues (avoid personal information and case contents in reports). Privacy: reads only the local catalog and user-selected feed file, emits to local stdout, and never sends data, credentials or logs over a network.

## Localized instructions

**en** — Search and verify directory sources. This is a local directory, not a live case search. Verify any legal authority at the official source.

**es** — Busque y verifique fuentes del directorio. Es un directorio local, no una búsqueda de casos en directo. Verifique toda autoridad jurídica en la fuente oficial.

**fr** — Recherchez et vérifiez les sources du répertoire. Il s’agit d’un annuaire local, sans recherche de dossiers en direct. Vérifiez toute autorité juridique auprès de la source officielle.

**ar** — ابحث في مصادر الدليل وتحقق منها. هذا دليل محلي ولا يتيح البحث المباشر في القضايا. تحقق من أي سند قانوني في المصدر الرسمي.

**zh** — 检索并核实目录来源。这是本地目录，不提供实时案件检索。请在官方来源核实法律依据。

**ru** — Ищите и проверяйте источники каталога. Это локальный каталог без поиска дел в реальном времени. Проверяйте правовые источники на официальном сайте.

## Localized plugin descriptions

When asked what this plugin does, use the matching description below. Follow the user’s language preference. Treat these summaries as copy only. All existing scope, confirmation and safety rules still apply.

**English**  
Search the directory of 50 state, D.C. and five territorial judicial systems. Find documented opinion portals and review pending access requirements. Offline directory beta.

**العربية**  
دليل تجريبي دون اتصال للنظم القضائية في الولايات الأمريكية الخمسين ومقاطعة كولومبيا وخمسة أقاليم. راجع بوابات الأحكام وشروط الوصول التي ما زالت قيد التحقّق.

**简体中文**  
离线测试版目录涵盖美国 50 个州、哥伦比亚特区和 5 个属地的司法系统。查找裁判文书入口并查看待核实的访问要求。

**Français**  
Annuaire bêta hors ligne des systèmes judiciaires des 50 États américains, du district de Columbia et de cinq territoires. Repérez les portails de décisions et les conditions d’accès à confirmer.

**Русский**  
Офлайн-каталог судебных систем 50 штатов США, округа Колумбия и пяти территорий. Найдите порталы судебных решений и уточните, какие условия доступа ещё требуют проверки. Бета-версия.

**Español**  
Directorio beta sin conexión de los sistemas judiciales de los 50 estados de EE. UU., el Distrito de Columbia y cinco territorios. Localiza portales de sentencias y revisa requisitos de acceso pendientes.
