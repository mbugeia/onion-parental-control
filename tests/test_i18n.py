import json
import os
import string
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
pygame = pytest.importorskip("pygame")

from parental import i18n  # noqa: E402

LANG = Path(i18n.LANG_DIR)
LANGUAGES = sorted(p.stem for p in LANG.glob("*.json"))


def texts(code):
    return json.loads((LANG / (code + ".json")).read_text(encoding="utf-8"))


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


@pytest.mark.parametrize("stored, expected", [
    ('{"language": "fr.lang"}', "fr"), ('{"language": "pt-BR.lang"}', "pt-BR"),
    ('{"language": 3}', "en"), ("{}", "en"), ("{", "en"), (None, "en")])
def test_language_selected_in_onion(tmp_path, stored, expected):
    path = tmp_path / "system.json"
    if stored is not None:
        path.write_text(stored)
    assert i18n.onion_language(str(path)) == expected


def test_texts_follow_onion(tmp_path, monkeypatch):
    path = tmp_path / "system.json"
    monkeypatch.setattr(i18n, "ONION_SETTINGS", str(path))
    for language, expected in (("fr.lang", "Oui"), ("en.lang", "Yes"), ("ko.lang", "Yes")):
        path.write_text(json.dumps({"language": language}))
        i18n.load()
        assert i18n.t("yes") == expected


def test_missing_texts_and_regional_variants(tmp_path, monkeypatch):
    monkeypatch.setattr(i18n, "LANG_DIR", str(tmp_path))
    (tmp_path / "en.json").write_text('{"a": "en", "b": "en", "c": "en"}')
    (tmp_path / "pt.json").write_text('{"a": "pt", "b": "pt"}')
    (tmp_path / "pt-BR.json").write_text('{"a": "br"}')
    i18n.load("pt-BR")
    assert [i18n.t(k) for k in "abc"] == ["br", "pt", "en"]
    i18n.load("../../evil")
    assert i18n.t("a") == "en"


def test_french():
    i18n.load("fr")
    assert i18n.plural("warning.limit", 1) == u"Plus que 1 minute\nde jeu aujourd'hui"
    assert i18n.plural("warning.limit", 2) == u"Plus que 2 minutes\nde jeu aujourd'hui"
    assert i18n.clock(8, 0) == u"8 h 00"


@pytest.mark.parametrize("code", LANGUAGES)
def test_translations_are_usable(code):
    english, translated = texts("en"), texts(code)
    assert set(translated) <= set(english)
    for key, text in translated.items():
        assert fields(text) == fields(english[key]), key


# key prefix -> (font size, width available)
LIMITS = [("lock.bedtime.title", 48, 620), ("lock.limit.title", 48, 620), ("lock.", 32, 620),
          ("code.help", 22, 620), ("code.", 44, 620), ("recovery.title", 44, 620),
          ("recovery.help", 22, 620), ("recovery.use", 26, 620), ("recovery.", 30, 620),
          ("button.", 38, 115), ("choice.title", 40, 620), ("choice.help", 22, 620),
          ("choice.extra", 34, 420), ("choice.", 34, 460), ("menu.help", 20, 620), ("menu.", 28, 450)]


@pytest.mark.parametrize("code", LANGUAGES)
def test_translations_fit_on_the_screen(code):
    pygame.init()
    i18n.load(code)
    for key in texts("en"):
        if key == "menu.summary":
            continue
        rule = next((l for l in LIMITS if key.startswith(l[0])), None)
        if rule is None:
            continue
        sample = {"time": i18n.clock(20, 30), "n": 240}
        text = i18n.t(key, **{f: sample[f] for f in fields(texts("en")[key])})
        font = pygame.font.Font(None, rule[1])
        assert font.size(text)[0] <= rule[2], (key, text)
        assert None not in font.metrics(text), (key, "character missing from the font")
