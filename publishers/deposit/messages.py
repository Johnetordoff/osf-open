"""Interface text in the six UN languages. Research text is never translated."""
import json
import locale
import os
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent


@cache
def catalog():
    return json.loads((HERE / "messages.json").read_text(encoding="utf-8"))


def pick(value=None):
    """Explicit choice first, then the person's environment, then English."""
    tag = value or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    if not tag:
        try:
            tag = locale.getlocale()[0] or ""
        except ValueError:
            tag = ""
    base = tag.replace("_", "-").split(".")[0].split("-")[0].lower()
    base = "zh-hans" if base == "zh" else base
    return base if base in catalog()["languages"] else "en"


def direction(lang):
    return "rtl" if lang == "ar" else "ltr"


class Text(dict):
    def __missing__(self, key):
        return "—"


def say(lang, key, **params):
    """Unknown keys fall back to the key itself, so a missing translation never hides a problem."""
    row = catalog()["text"].get(key)
    if not row:
        return key
    return row[catalog()["languages"].index(lang)].format_map(Text(params))
