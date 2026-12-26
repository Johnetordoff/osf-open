---
name: court-source-directory
description: "Use when the user wants the official opinion source for a U.S. federal appeals, district or bankruptcy court."
---

# Finder for U.S. Federal Courts

Use the bundled local directory to resolve 202 surveyed court/source scopes. Read `references/guide.md` for what the entries mean. Only use this for research discovery and source routing. It does not execute live search or retrieve court files.

Run from this skill directory using Python 3.10+.

- `python3 scripts/court_finder.py search "Pennsylvania"` (use a place, a court name, a court code or a short name such as EDNY, N.D. Cal., 9th Cir. or Bankr. D. Del.)
- `python3 scripts/court_finder.py lookup "govinfo:paed"` (use the exact ID a search returned)
- `python3 scripts/court_finder.py route "govinfo:paed"` (the official source, the court's own site, the access rules and the next step)
- `python3 scripts/court_finder.py --language es search "Pennsylvania"` (notices in ar, zh, en, fr, ru or es. Names stay in English)
- For a GovInfo court whose entry says `listed`, with an RSS file the user saved: `python3 scripts/court_finder.py import-feed "govinfo:meb" /path/to/feed.xml`. Add `--id` with an opinion ID to pick one. It reads the local file only, and the result is an unverified snapshot.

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
Search the documented federal court directory by jurisdiction, court code and type, and locate official public opinion sources. Offline directory beta.

**العربية**  
ابحث في الدليل التجريبي للمحاكم الفيدرالية الأمريكية دون اتصال حسب الاختصاص أو رمز المحكمة أو نوعها، وحدّد المصادر الرسمية للأحكام المنشورة.

**简体中文**  
按司法辖区、法院代码或类型检索美国联邦法院离线测试版目录，查找公开裁判文书的官方来源。

**Français**  
Consultez l’annuaire bêta hors ligne des tribunaux fédéraux américains par ressort, code ou type de tribunal et repérez les sources officielles de décisions publiques.

**Русский**  
Ищите в офлайн-каталоге федеральных судов США по юрисдикции, коду или типу суда и находите официальные источники опубликованных решений. Бета-версия.

**Español**  
Busca por jurisdicción, código o tipo de tribunal en el directorio federal de EE. UU. Localiza fuentes oficiales de resoluciones públicas. Versión beta sin conexión.
