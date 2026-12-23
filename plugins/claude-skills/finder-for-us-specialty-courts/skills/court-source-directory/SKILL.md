---
name: court-source-directory
description: "Use when the user wants the official source for a specialized U.S. court, such as the Tax Court, military appeals courts, immigration appeals or tribal courts."
---

# Finder for U.S. Specialized Courts

Use the bundled local directory to resolve 19 surveyed court/source scopes. Read `references/guide.md` for what the entries mean. Only use this for research discovery and source routing. It does not execute live search or retrieve court files.

Run from this skill directory using Python 3.10+.

- `python3 scripts/court_finder.py search "military"` (use a place, court name or court code)
- `python3 scripts/court_finder.py lookup "special:caaf"` (use the exact ID a search returned)
- `python3 scripts/court_finder.py route "special:caaf"` (the source, access note and evidence for one entry)
- `python3 scripts/court_finder.py --language es search "military"` (notices in ar, zh, en, fr, ru or es. Names stay in English)
- For a GovInfo court whose entry says `listed`, with an RSS file the user saved: `python3 scripts/court_finder.py import-feed "govinfo:cit" /path/to/feed.xml`. Add `--id` with an opinion ID to pick one. It reads the local file only, and the result is an unverified snapshot.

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
Find official-source leads for specialized national courts, military, administrative and tribal adjudication. Offline directory beta.

**العربية**  
دليل تجريبي دون اتصال يوجّهك إلى المصادر الرسمية للمحاكم الأمريكية المتخصصة والقضاء العسكري والإداري والقبلي. لا يبحث في القضايا مباشرةً.

**简体中文**  
离线测试版目录。查找美国专门法院以及军事、行政和部落裁判机构的官方来源线索，不提供实时案件检索。

**Français**  
Annuaire bêta hors ligne des sources officielles des juridictions spécialisées, militaires, administratives et tribales des États-Unis. Aucune recherche de dossiers en direct.

**Русский**  
Офлайн-каталог официальных источников по специализированным судам США, военным, административным и племенным органам. Бета-версия без онлайн-поиска дел.

**Español**  
Directorio beta sin conexión para localizar fuentes oficiales de tribunales especializados de EE. UU. y órganos militares, administrativos y tribales. Sin búsqueda de causas en vivo.
