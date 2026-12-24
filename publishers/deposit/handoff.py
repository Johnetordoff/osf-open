"""A deposit folder that works with no network, script or account, for every destination class.

It holds one accessible page in the author's language, the details as JSON and a checksum list.
"""
import json
import os
from html import escape
from pathlib import Path

from . import packet as pk
from .adapters import names
from .messages import catalog, direction, say
from .transport import Rejected

STYLE = """:root{color-scheme:light dark;font:100%/1.6 system-ui,sans-serif}
*{box-sizing:border-box}
body{margin:0 auto;max-width:48rem;padding:max(1rem,env(safe-area-inset-top)) max(1rem,env(safe-area-inset-right)) 2rem max(1rem,env(safe-area-inset-left));overflow-wrap:anywhere}
h1{font-size:clamp(1.6rem,6vw,2.4rem);line-height:1.2}
h2{font-size:1.2rem;margin-block:1.8rem .5rem}
.status{border-inline-start:.3rem solid #175c43;padding:.6rem 1rem;background:color-mix(in srgb,currentColor 7%,transparent)}
dt{font-weight:600;margin-block-start:.9rem}
dd{margin:0;white-space:pre-wrap}
code{font-size:.85em;user-select:all}
li{margin-block:.4rem}
a{display:inline-block;padding-block:.45rem}
footer{margin-block-start:2.5rem;border-block-start:1px solid;padding-block-start:1rem;font-size:.9rem}
@media print{a::after{content:" (" attr(href) ")"}}"""
POLICY = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
SHOWN = ("title", "creators", "description", "kind", "keywords", "subjects", "license", "visibility", "embargo_until",
         "publication_date", "contact", "related")
FOOTER = {
    "en": "Open Scholarship Framework. Independent of the Center for Open Science and of the listed institutions.",
    "es": "Open Scholarship Framework. Independiente del Center for Open Science y de las instituciones mencionadas.",
    "fr": "Open Scholarship Framework. Indépendant du Center for Open Science et des établissements cités.",
    "ar": "Open Scholarship Framework. مبادرة مستقلة عن Center for Open Science وعن المؤسسات المذكورة.",
    "ru": "Open Scholarship Framework. Проект независим от Center for Open Science и указанных учреждений.",
    "zh-hans": "Open Scholarship Framework。独立于 Center for Open Science 及所列机构。",
}


def _value(packet, key):
    value = packet.get(key)
    if not value:
        return None
    if key == "creators":
        return "\n".join(" · ".join(filter(None, (name, c.get("affiliation"), c.get("orcid"))))
                         for name, c in zip(names(packet), value))
    if key == "contact":
        return f"{value['name']} · {value['email']}"
    return "\n".join(value) if isinstance(value, list) else str(value)


def page(campus, dest, packet, files, issues, lang):
    t = lambda key, **kw: escape(say(lang, key, **kw))  # noqa: E731
    out = [f'<!doctype html>\n<html lang="{lang}" dir="{direction(lang)}"><head><meta charset="utf-8">',
           f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">',
           '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer">',
           f'<title>{t("heading")}</title><style>{STYLE}</style></head><body><main>',
           f'<h1>{t("heading")}</h1><p><bdi>{escape(campus["name"])}</bdi> · <bdi>{escape(dest["name"])}</bdi></p>',
           f'<p class="status"><strong>{t("nothing_sent")}</strong><br>{t("class_" + dest["class"])}</p>',
           f'<h2>{t("steps")}</h2><ol><li>{t("step_open")}<br>']
    links = dict.fromkeys([dest.get("guide") or dest["url"], dest["url"]])
    out += [f'<a href="{escape(u)}" rel="noopener noreferrer"><bdi dir="ltr">{escape(u)}</bdi></a><br>' for u in links]
    out.append(f'</li><li>{t("step_copy")}</li><li>{t("step_files")}</li><li>{t("step_keep")}</li></ol>')
    if issues:
        out.append(f'<h2>{t("still_open")}</h2><ul>')
        out += [f'<li>{t(code, field=field)}</li>' for code, field in issues]
        out.append("</ul>")
    out.append(f'<h2>{t("details")}</h2><dl>')
    for key in SHOWN:
        value = _value(packet, key)
        if value:
            out.append(f'<dt>{t("f_" + key)}</dt><dd dir="auto">{escape(value)}</dd>')
    out.append(f'</dl><h2>{t("files")}</h2><ul>')
    out += [f'<li><bdi>{escape(f["name"])}</bdi><br>{t("f_size")}: <bdi dir="ltr">{f["size"]}</bdi><br>'
            f'<code dir="ltr">SHA-256 {f["sha256"]}</code><br><code dir="ltr">MD5 {f["md5"]}</code></li>' for f in files]
    out.append(f'</ul></main><footer><p>{t("checked")}: <time dir="ltr">{escape(dest["checked"])}</time></p>'
               f'<p>{escape(FOOTER[lang])}</p>')
    if lang != "en":
        out.append(f'<p>{t("not_reviewed")}</p>')
    out.append("</footer></body></html>\n")
    return "\n".join(out)


def write(folder, campus, dest, packet, files, issues, lang):
    folder = Path(folder)
    try:
        folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError:
        raise Rejected("handoff_exists") from None
    if lang not in catalog()["languages"]:
        lang = "en"
    bodies = {
        "deposit.html": page(campus, dest, packet, files, issues, lang),
        "packet.json": json.dumps(packet, indent=2, ensure_ascii=False) + "\n",
        "files.json": json.dumps({"format": "osf-publisher/files-v1", "files": pk.manifest(files)}, indent=2,
                                 ensure_ascii=False) + "\n",
        # The format `sha256sum -c` and `shasum -a 256 -c` read.
        "SHA256SUMS": "".join(f"{f['sha256']}  {f['name']}\n" for f in files),
    }
    for name, body in bodies.items():
        fd = os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(body)
    return folder
