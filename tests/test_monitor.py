import json
from datetime import datetime, timedelta

import pytest

from parental import i18n
from parental.monitor import FAST, INTERVAL, Monitor
from parental.rules import add_extra_time
from parental.storage import load_day, load_settings, save_day

LIMIT = {"limit": {"enabled": True, "weekday_min": 15}}


class Console(object):
    """A fake console: a clock, a game, a menu, and what the monitor did to them."""

    def __init__(self, folder, settings=LIMIT):
        self.folder = str(folder)
        if settings is not None:
            (folder / "settings.json").write_text(json.dumps(settings))
        self.now = datetime(2026, 12, 23, 15, 0)
        self.playing, self.menu = True, False
        self.warnings, self.quits, self.locks, self.logs = [], 0, 0, []
        self.monitor = Monitor(self.folder, clock=lambda: self.now, games=self,
                               menu_visible=lambda: self.menu, lock=self.lock, log=self.logs.append)

    def running(self):
        return self.playing

    def warn(self, text):
        self.warnings.append(text)

    def quit(self):
        self.quits += 1
        return True

    def lock(self):
        self.locks += 1

    def forward(self, seconds=INTERVAL, n=1):
        for _ in range(n):
            self.now += timedelta(seconds=seconds)
            self.monitor.tick()

    def back_to_menu(self):
        self.playing, self.menu = False, True

    def day(self):
        return load_day(self.folder, self.now)

    def set_played(self, seconds):
        save_day(self.folder, dict(self.day(), seconds=seconds))


@pytest.fixture
def console(tmp_path, monkeypatch):
    monkeypatch.setattr(i18n, "ONION_SETTINGS", str(tmp_path / "system.json"))
    c = Console(tmp_path)
    c.monitor.tick()
    return c


def test_counts_play_time_only(console):
    console.forward(n=4)
    assert console.day()["seconds"] == 120
    console.back_to_menu()
    console.forward(n=4)
    assert console.day()["seconds"] == 120


def test_clock_jumps_are_capped(console):
    console.forward(4 * 3600)
    console.forward(60)
    assert console.day()["seconds"] <= 2 * INTERVAL + 60
    before = console.day()["seconds"]
    console.forward(-3600)
    console.forward(60)
    assert console.day()["seconds"] <= before + 60


def test_warns_once_per_threshold(console):
    console.forward(n=30)
    assert console.warnings == ["10 minutes left\nto play today", "2 minutes left\nto play today"]


def test_warning_in_the_current_language(console, tmp_path):
    (tmp_path / "system.json").write_text('{"language": "fr.lang"}')
    console.set_played(810)
    console.forward()
    assert console.warnings == [u"Plus que 1 minute\nde jeu aujourd'hui"]


def test_no_warning_while_the_game_is_loading(console):
    console.back_to_menu()
    console.forward()
    console.set_played(400)
    console.playing = True
    console.forward()
    assert console.warnings == []
    console.forward()
    assert len(console.warnings) == 1


def test_closes_the_game_then_locks_before_it_can_be_started_again(console):
    assert console.monitor.next_delay() == INTERVAL
    console.forward(n=31)
    assert console.quits and not console.locks
    assert console.monitor.next_delay() == FAST <= 2
    console.back_to_menu()
    console.forward(FAST)
    assert console.locks == 1


def test_logs_a_closure_only_when_a_request_was_sent(console):
    console.quit = lambda: False
    console.forward(n=40)
    assert not [l for l in console.logs if "closing" in l]


def test_extra_time_given_on_the_lock_screen_is_kept(console):
    console.forward(n=31)
    console.back_to_menu()

    def parents_add_time():
        console.locks += 1
        save_day(console.folder, add_extra_time(console.day(), load_settings(console.folder), console.now))
    console.monitor.lock = parents_add_time
    console.forward(n=4)
    assert console.locks == 1 and console.day()["extra_s"] == 1800 + 30  # 30 s played beyond the limit


def test_lock_screen_sees_unsaved_seconds(console):
    seen = []
    console.monitor.lock = lambda: seen.append(console.day()["seconds"])
    console.forward(n=30)
    console.forward(20)
    console.back_to_menu()
    console.forward(20)
    assert seen and seen[0] >= 900


def test_does_nothing_without_settings(tmp_path):
    c = Console(tmp_path, settings=None)
    c.forward(n=100)
    assert not (c.warnings or c.quits or c.locks or c.logs)


def test_unreadable_settings_are_logged_once(tmp_path):
    c = Console(tmp_path, settings=None)
    (tmp_path / "settings.json").write_text('{"lim')
    c.forward(n=3)
    assert len(c.logs) == 1 and "unreadable" in c.logs[0]


def test_errors_are_logged_and_survived(console):
    def broken():
        raise RuntimeError("boom")
    console.running = broken
    console.forward()
    assert any("boom" in l for l in console.logs)


def test_one_warning_when_both_thresholds_are_already_passed(console):
    console.set_played(810)  # 1 min 30 left when the game starts
    console.forward(5)
    console.forward(5)
    assert console.warnings == ["2 minutes left\nto play today"]
