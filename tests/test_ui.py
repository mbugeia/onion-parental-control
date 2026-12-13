import copy
import json
import os
import signal
from datetime import datetime

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
pygame = pytest.importorskip("pygame")

from parental import ui  # noqa: E402
from parental.codes import hash_code, matches  # noqa: E402
from parental.rules import BLOCKED, DEFAULT_RULES, evaluate, new_day, unlock  # noqa: E402
from parental.storage import load_day, load_settings, save_day  # noqa: E402

NOW = datetime(2026, 12, 23, 21, 0)
CODE = ["A", "B", "X", "Y", "L", "R"]
ENTER = CODE + ["START"]


class FakeScreen(object):
    """Presses the given buttons, then stays idle; draws for real on a hidden surface."""

    def __init__(self, *buttons):
        pygame.init()
        self.buttons = list(buttons)
        self.surface = pygame.Surface((640, 480))

    def show(self):
        pass

    def button(self, timeout=None):
        if self.buttons:
            return self.buttons.pop(0)
        assert timeout, "this screen would wait forever"


def install(folder, **sections):
    s = copy.deepcopy(DEFAULT_RULES)
    for section, values in sections.items():
        s[section].update(values)
    s.update(parent_code=hash_code(CODE), recovery_code=None)
    (folder / "settings.json").write_text(json.dumps(s))
    return str(folder)


def blocked(folder):
    """Blocked at any time of the day: no play time left at all."""
    d = install(folder, limit={"enabled": True, "weekday_min": 1, "weekend_min": 1})
    save_day(d, dict(new_day(datetime.now()), seconds=60))
    return d


def today(folder):
    return load_day(folder, datetime.now())


def run_lock(folder, *buttons):
    off = []
    ui.run_lock(FakeScreen(*buttons), folder, lambda: off.append(1))
    return bool(off)


def test_lock_texts():
    s = copy.deepcopy(DEFAULT_RULES)
    s["bedtime"]["enabled"] = True
    assert ui.lock_texts(evaluate(s, new_day(NOW), NOW))[1] == "The console is asleep until 8:00"
    s["bedtime"]["enabled"], s["limit"]["enabled"] = False, True
    assert ui.lock_texts(evaluate(s, dict(new_day(NOW), seconds=99999), NOW))[0] == "That's all for today!"


def test_lock_turns_the_console_off_when_left_alone(tmp_path):
    assert run_lock(blocked(tmp_path))


def test_lock_add_adjustable_time(tmp_path):
    d = blocked(tmp_path)
    assert not run_lock(d, "A", *ENTER + ["LEFT", "Y", "Y", "A"])
    assert today(d)["extra_s"] == 13 * 60


def test_lock_unlock_until_tomorrow(tmp_path):
    d = blocked(tmp_path)
    assert not run_lock(d, "A", *ENTER + ["DOWN", "A"])
    assert today(d)["unlocked_until"]


def test_lock_settings(tmp_path):
    d = blocked(tmp_path)
    switch_limit_off_and_save = ["DOWN"] * 3 + ["A"] + ["DOWN"] * 6 + ["A"]
    assert not run_lock(d, "A", *ENTER + ["DOWN", "DOWN", "A"] + switch_limit_off_and_save)
    assert load_settings(d)["limit"]["enabled"] is False


def test_wrong_code_keeps_the_lock(tmp_path):
    d = blocked(tmp_path)
    assert run_lock(d, "A", *(["UP"] * 6 + ["START"]) * 3)
    assert evaluate(load_settings(d), today(d), datetime.now()).type == BLOCKED


def test_first_setup_creates_both_codes(tmp_path, monkeypatch):
    recovery = ["UP", "DOWN"] * 4
    monkeypatch.setattr(ui, "new_recovery_code", lambda: recovery)
    too_short, typo = ["A", "START"], ENTER + ["A"] + ENTER
    ui.run_settings(FakeScreen(*too_short + typo + ENTER + ENTER + ["A", "START", "B"]), str(tmp_path))
    s = load_settings(str(tmp_path))
    assert matches(CODE, s["parent_code"]) and matches(recovery, s["recovery_code"])
    assert not s["bedtime"]["enabled"] and not s["limit"]["enabled"]


@pytest.mark.parametrize("buttons", [["MENU"], ENTER + ["MENU"] + ["MENU"], ENTER + ENTER + ["MENU"]])
def test_cancelled_setup_saves_nothing(tmp_path, buttons):
    ui.run_settings(FakeScreen(*buttons), str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_settings_need_the_code(tmp_path):
    d = install(tmp_path)
    ui.run_settings(FakeScreen("MENU"), d)
    ui.run_settings(FakeScreen(*(["UP"] * 6 + ["START"]) * 3), d)
    ui.run_settings(FakeScreen(*ENTER + ["B"]), d)


def test_change_the_code(tmp_path):
    d, new = install(tmp_path), ["UP"] * 6
    go_to_code, then_save = ["UP", "UP", "A"], ["DOWN", "A"]
    ui.run_settings(FakeScreen(*ENTER + go_to_code + (new + ["START"]) * 2 + then_save), d)
    assert matches(new, load_settings(d)["parent_code"])


def test_new_limit_replaces_a_running_unlock(tmp_path):
    d, now = install(tmp_path), datetime.now()
    save_day(d, dict(unlock(new_day(now), load_settings(d), now), seconds=99999))
    ui.settings_menu(FakeScreen(*["DOWN"] * 3 + ["A"] + ["DOWN"] * 6 + ["A"]), d, load_settings(d))
    assert evaluate(load_settings(d), today(d), now).type == BLOCKED


def test_opening_the_screen_is_bounded_in_time(monkeypatch):
    """set_mode may wait for the terminal forever: an alarm must interrupt it."""
    alarms, seen = [], []
    real = pygame.display.set_mode
    monkeypatch.setattr(signal, "alarm", alarms.append)
    monkeypatch.setattr(pygame.display, "set_mode", lambda *a: seen.append(list(alarms)) or real(*a))
    ui.Screen()
    assert seen == [[ui.OPEN_TIMEOUT]] and alarms == [ui.OPEN_TIMEOUT, 0]


def test_every_refresh_resets_the_display():
    calls = []
    screen = ui.Screen(lambda: calls.append(1))
    opened = len(calls)
    screen.show()
    assert opened == 1 and len(calls) == 2
