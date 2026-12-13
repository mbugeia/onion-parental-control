# -*- coding: utf-8 -*-
"""Texts in the language selected in Onion (lang/<code>.json), English otherwise."""
import os

from .storage import read_json

ONION_SETTINGS = "/mnt/SDCARD/system.json"
LANG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lang")
DEFAULT = "en"

_texts = {}


def onion_language(path=None):
    """Onion stores the name of its own language file, for example "fr.lang" or "pt-BR.lang"."""
    name = (read_json(path or ONION_SETTINGS) or {}).get("language")
    try:
        return name[:-len(".lang")] if name.endswith(".lang") else name
    except (AttributeError, TypeError):
        return DEFAULT


def load(language=None):
    """Load a language (Onion's by default). A missing text falls back to English."""
    global _texts
    language = language or onion_language()
    texts = {}
    for code in (DEFAULT, language.split("-")[0], language):
        if os.path.basename(code) == code:
            texts.update(read_json(os.path.join(LANG_DIR, code + ".json")) or {})
    _texts = texts


def t(key, **values):
    if not _texts:
        load()
    return _texts[key].format(**values) if values else _texts[key]


def plural(key, n):
    return t(key + (".one" if n == 1 else ".other"), n=n)


def duration(minutes):
    return t("format.duration", h=minutes // 60, m=minutes % 60)


def clock(hour, minute):
    return t("format.clock", h=hour, m=minute)
