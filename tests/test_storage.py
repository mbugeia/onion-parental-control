import json
from datetime import datetime

from parental.codes import hash_code
from parental.storage import (code_accepted, load_day, load_settings, save_day, save_settings,
                              settings_unreadable, write_json)

NOW = datetime(2026, 12, 23, 15, 0)


def test_missing_or_corrupt_settings(tmp_path):
    folder = str(tmp_path)
    assert load_settings(folder) is None and not settings_unreadable(folder)
    for content in ('{"bedt', "[]"):
        (tmp_path / "settings.json").write_text(content)
        assert load_settings(folder) is None and settings_unreadable(folder)


def test_settings_are_completed_with_defaults(tmp_path):
    (tmp_path / "settings.json").write_text('{"limit": {"enabled": true}}')
    s = load_settings(str(tmp_path))
    assert s["limit"] == {"enabled": True, "weekday_min": 90, "weekend_min": 120}
    assert s["bedtime"]["enabled"] is False and s["parent_code"] is None


def test_save_then_load(tmp_path):
    (tmp_path / "settings.json").write_text("{}")
    s = load_settings(str(tmp_path))
    s["limit"]["weekday_min"] = 60
    save_settings(str(tmp_path), s)
    assert load_settings(str(tmp_path)) == s


def test_day_rolls_over(tmp_path):
    save_day(str(tmp_path), {"date": "2026-12-23", "seconds": 120, "extra_s": 0,
                             "extended_until": None, "unlocked_until": None})
    assert load_day(str(tmp_path), NOW)["seconds"] == 120
    assert load_day(str(tmp_path), datetime(2026, 12, 24, 9, 0))["seconds"] == 0


def test_corrupt_day_starts_afresh(tmp_path):
    for content in ('{"da', '{"date": "2026-12-23", "seconds": "x"}'):
        (tmp_path / "day.json").write_text(content)
        assert load_day(str(tmp_path), NOW)["seconds"] == 0


def test_atomic_write(tmp_path):
    (tmp_path / "f.json.tmp").mkdir()  # temporary file of another process
    path = tmp_path / "sub" / "f.json"
    write_json(str(path), {"a": 1})
    assert json.loads(path.read_text()) == {"a": 1}
    assert [p.name for p in (tmp_path / "sub").iterdir()] == ["f.json"]


def test_both_codes_are_accepted():
    recovery, parent = ["A", "B", "X", "Y"] * 2, ["UP"] * 6
    s = {"parent_code": None, "recovery_code": hash_code(recovery)}
    assert code_accepted(s, recovery) and not code_accepted(s, parent)
    s["parent_code"] = hash_code(parent)
    assert code_accepted(s, parent) and code_accepted(s, recovery)
