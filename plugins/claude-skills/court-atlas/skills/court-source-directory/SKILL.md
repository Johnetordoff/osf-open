---
name: court-source-directory
description: "Use when the user wants to know where a U.S. court publishes its opinions or records, and what access requires. Covers federal, state, territorial and specialized courts."
---

# Court Atlas

This directory lists 277 official sources of court opinions. It works offline. It says where a court publishes and what access requires. It does not search cases or fetch opinions.

Run from the skill folder using Python 3.10+:

- `python3 scripts/court_finder.py search "N.D. Cal."` (a name, a state, a court code or a short name such as EDNY, 9th Cir. or Bankr. D. Del.)
- `python3 scripts/court_finder.py search "" --limit 20`
- `python3 scripts/court_finder.py lookup "govinfo:ca1"`
- `python3 scripts/court_finder.py route "govinfo:ca1"`
- `python3 scripts/court_finder.py --language es lookup "govinfo:ca1"`

The route command gives the official source, the court's own site, the access rules and the next step. Quote the access rules and the link as given. Nothing is sent anywhere. For a GovInfo scope explicitly listed in the survey, import a user-selected local RSS XML file via `import-feed COURT_ID FILE`. The result is an unverified local snapshot. Never fetch private records, do paid PACER requests, bypass access restrictions, automate browser challenges, or use an alternate account or proxy. No party profiles, filings, personal background searches, or legal advice. No network access, telemetry, persistent queries or secret collection. Preserve source limits and shared cooldowns. Verify jurisdiction, current law and legal citation at the original source.

Support: https://github.com/Johnetordoff/osf-open/issues (no personal data or case contents in reports).

## Language instructions

**en** — Find official court sources. Verify every legal authority with the original source. Local directory beta only.
**es** — Encuentre fuentes judiciales oficiales. Verifique toda autoridad jurídica en la fuente original. Solo directorio local en fase beta.
**fr** — Trouvez les sources judiciaires officielles. Vérifiez toute autorité juridique auprès de la source originale. Annuaire local en version bêta uniquement.
**ar** — اعثر على المصادر القضائية الرسمية. تحقق من كل مرجع قانوني من مصدره الأصلي. دليل محلي تجريبي فقط.
**zh** — 查找官方法院资料。在原始来源核实所有法律依据。仅限本地目录测试版。
**ru** — Найдите официальные судебные источники. Проверяйте правовые основания по первоисточнику. Только локальный каталог в бета-версии.
