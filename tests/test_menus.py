import copy
from datetime import datetime

from parental.menus import LINES, CodeEntry, SettingsMenu
from parental.rules import ALLOWED, BLOCKED, DEFAULT_RULES, evaluate, new_day

NOW = datetime(2026, 12, 23, 21, 0)  # after the default bedtime


def menu(**sections):
    s = copy.deepcopy(DEFAULT_RULES)
    for section, values in sections.items():
        s[section].update(values)
    return SettingsMenu(s, new_day(NOW), NOW)


def go(m, key, *buttons):
    while LINES[m.selection][0] != key:
        m.press("DOWN")
    return [m.press(b) for b in buttons][-1] if buttons else None


def state(m):
    return evaluate(m.settings, m.day, NOW).type


def line(m, key):
    return m.lines()[[k for k, _ in LINES].index(key)][1]


def test_code_entry():
    entry = CodeEntry()
    for b in ["A", "B", "X", "Y", "L", "R"]:
        assert entry.press(b) is None
    entry.press("SELECT")
    assert entry.sequence == ["A", "B", "X", "Y", "L"]
    for _ in range(5):
        entry.press("UP")
    assert len(entry.sequence) == 8
    assert entry.press("START") == "CONFIRM" and entry.press("MENU") == "CANCEL"


def test_clock_by_quarter_of_an_hour():
    m = menu()
    go(m, "allowed_until", "RIGHT")
    assert m.settings["bedtime"]["allowed_until"] == "20:45"
    m.settings["bedtime"]["allowed_until"] = "23:45"
    go(m, "allowed_until", "RIGHT")
    assert m.settings["bedtime"]["allowed_until"] == "00:00"
    go(m, "allowed_until", "LEFT")
    assert m.settings["bedtime"]["allowed_until"] == "23:45"


def test_clock_by_the_minute():
    m = menu(bedtime={"allowed_until": "00:00"})
    for button, expected in (("Y", "23:59"), ("RIGHT", "00:00"), ("X", "00:01"), ("LEFT", "00:00")):
        go(m, "allowed_until", button)
        assert m.settings["bedtime"]["allowed_until"] == expected


def test_switches():
    m = menu()
    for button, expected in (("RIGHT", True), ("A", False), ("LEFT", True)):
        go(m, "bedtime", button)
        assert m.settings["bedtime"]["enabled"] is expected


def test_durations_are_bounded_and_snap_to_quarters():
    m = menu(limit={"weekday_min": 15, "weekend_min": 240})
    steps = (("LEFT", 1), ("LEFT", 1), ("RIGHT", 15), ("RIGHT", 30), ("X", 31), ("X", 32), ("Y", 31), ("LEFT", 30))
    for button, expected in steps:
        go(m, "weekday", button)
        assert m.settings["limit"]["weekday_min"] == expected
    for button in ("RIGHT", "X"):
        go(m, "weekend", button)
        assert m.settings["limit"]["weekend_min"] == 240


def test_actions():
    m = menu()
    assert go(m, "code", "A") == "CHANGE_CODE"
    assert go(m, "save", "A") == "SAVE"
    assert m.press("B") == "CANCEL"


def test_x_and_y_do_nothing_on_other_lines():
    m = menu()
    for key in ("bedtime", "limit", "unlock", "extra"):
        before = (copy.deepcopy(m.settings), dict(m.day))
        go(m, key, "X", "Y")
        assert (m.settings, m.day) == before


def test_summary():
    m = menu(limit={"enabled": True})
    m.day["seconds"] = 1800
    assert m.summary() == [("Played today", "0 h 30"), ("Left", "1 h 00")]
    assert menu().summary()[1] == ("Left", "unlimited")


def test_extra_time_is_adjustable():
    m = menu(limit={"enabled": True, "weekday_min": 60}, bedtime={"enabled": True})
    assert state(m) == BLOCKED
    go(m, "extra", "RIGHT", "X")
    assert line(m, "extra") == "0 h 46" and m.day["extra_s"] == 0
    go(m, "extra", "A")
    assert m.day["extra_s"] == 46 * 60 and m.summary()[1][1] == "1 h 46"
    assert state(m) != BLOCKED


def test_unlock_is_visible_and_reversible():
    m = menu(bedtime={"enabled": True})
    assert line(m, "unlock") == "No"
    for button in ("A", "RIGHT"):
        go(m, "unlock", button)
        assert state(m) == ALLOWED and line(m, "unlock") == "Yes"
        assert m.summary()[1][1] == "unlocked until 8:00"
        go(m, "unlock", button)
        assert state(m) == BLOCKED


def test_expired_unlock_is_not_shown():
    m = menu()
    m.day["unlocked_until"] = "2026-12-23T08:00:00"
    assert line(m, "unlock") == "No"


def test_changing_a_rule_applies_it_right_away():
    m = menu()
    go(m, "unlock", "A")
    m.day["seconds"] = 99999
    go(m, "save")  # moving around the menu keeps the unlock
    assert state(m) == ALLOWED and line(m, "unlock") == "Yes"
    go(m, "limit", "A")
    assert state(m) == BLOCKED
