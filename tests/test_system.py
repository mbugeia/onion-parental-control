import json
import os
import struct
import time
from datetime import datetime

import pytest

from parental import i18n, system

CFG = b'video_fullscreen = "true"\nnetwork_cmd_enable = "false"\nnetwork_cmd_port = "55355"\n'


def test_network_commands(tmp_path):
    path = tmp_path / "retroarch.cfg"
    path.write_bytes(CFG + b"name = \"\xff\"\n")  # any other line is kept as is
    for _ in range(2):
        system.enable_network_commands(str(path))
    content = path.read_bytes()
    assert content.count(b"network_cmd_enable") == 1 and b'network_cmd_enable = "true"\n' in content
    assert b'network_cmd_port = "55355"' in content and b"\xff" in content
    system.enable_network_commands(str(tmp_path / "missing.cfg"))
    assert not (tmp_path / "missing.cfg").exists()


def test_app_entry_follows_the_language(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"label": "Parental control", "launch": "launch.sh"}')
    i18n.load("fr")
    system.translate_app_entry(str(path))
    config = json.loads(path.read_text())
    assert config["label"] == u"Contrôle parental" and config["launch"] == "launch.sh"


def start_lock(tmp_path, *running):
    killed = []
    for name in ("tmp", "sys"):
        (tmp_path / name).mkdir()
    (tmp_path / "sys" / ".runGameSwitcher").touch()
    system.start_lock_screen(lambda n: n in running, killed.append, str(tmp_path / "tmp"), str(tmp_path / "sys"))
    return killed


@pytest.mark.parametrize("menu, folder", [("MainUI", "tmp"), ("gameSwitcher", "sys")])
def test_onion_starts_the_lock_screen_in_place_of_the_menu(tmp_path, monkeypatch, menu, folder):
    resets = []
    monkeypatch.setattr(system, "reset_display", lambda: resets.append(1))
    assert start_lock(tmp_path, menu) == ["MainUI", "gameSwitcher"]
    assert "lock.sh" in (tmp_path / folder / "cmd_to_run.sh").read_text()
    assert (tmp_path / "sys" / ".runGameSwitcher").exists() == (menu == "MainUI")
    assert resets == [1]


def test_nothing_is_killed_without_a_menu(tmp_path):
    assert start_lock(tmp_path) == []
    assert not (tmp_path / "tmp" / "cmd_to_run.sh").exists()


def test_lock_survives_a_card_that_refuses_chmod(tmp_path, monkeypatch):
    def refuse(*args):
        raise OSError("vfat")
    monkeypatch.setattr(system.os, "chmod", refuse)
    assert start_lock(tmp_path, "MainUI")


class Panel(object):
    def __init__(self, closes_after):
        self.polls, self.closes_after, self.terminated = 0, closes_after, False

    def poll(self):
        self.polls += 1
        return 0 if self.polls > self.closes_after else None

    def terminate(self):
        self.terminated = True

    def wait(self):
        assert self.terminated


def warn(panel, monkeypatch):
    monkeypatch.setenv("ONION_LD_LIBRARY_PATH", "/lib")
    monkeypatch.setenv("PYTHONHOME", "/python")
    sent, started = [], []

    def popen(args, **options):
        if panel is None:
            raise OSError("missing")
        started.append((args, options))
        return panel
    system.warn(u"2 minutes\nleft", sent.append, popen, lambda s: None)
    return sent, started


def test_warning_pauses_the_game_while_the_panel_is_open(monkeypatch):
    panel = Panel(3)
    sent, [(args, options)] = warn(panel, monkeypatch)
    assert sent == ["PAUSE", "UNPAUSE"] and not panel.terminated
    assert args[-1] == b"2 minutes\\nleft" and args[2] == b"Play time"
    assert options["env"]["LD_LIBRARY_PATH"] == "/lib" and "PYTHONHOME" not in options["env"]


def test_ignored_warning_closes_by_itself(monkeypatch):
    panel = Panel(10 ** 6)
    sent, _ = warn(panel, monkeypatch)
    assert panel.terminated and sent[-1] == "UNPAUSE"


def test_game_resumes_even_without_a_panel(monkeypatch):
    sent, _ = warn(None, monkeypatch)
    assert sent == ["PAUSE", "SHOW_MSG 2 minutes left", "UNPAUSE"]


def test_time_zone_of_the_apps(tmp_path, monkeypatch):
    monkeypatch.setenv("TZ", "UTC0")
    (tmp_path / "tz").write_text("UTC-2\n")
    system.set_timezone(str(tmp_path / "tz"))
    assert datetime.fromtimestamp(0).hour == 2
    system.set_timezone(str(tmp_path / "missing"))
    assert datetime.fromtimestamp(0).hour == 0
    monkeypatch.undo()
    time.tzset()


def test_display_is_reset_after_a_game(tmp_path):
    """RetroArch leaves the display on another page: our screen would be invisible."""
    (tmp_path / "fb0").write_bytes(b"")
    kernel = {"info": struct.pack("<6I", 640, 480, 640, 1440, 0, 960) + b"\x07" * 136}
    written, notes = [], []

    def ioctl(fd, request, data):
        assert len(data) == 160 and request in (0x4600, 0x4601)
        if request == 0x4601:
            written.append(data)
            kernel["info"] = data
        return kernel["info"]
    for _ in range(2):
        system.reset_display(str(tmp_path / "fb0"), ioctl, notes.append)
    assert len(written) == len(notes) == 1 and "960" in notes[0]
    assert written[0][20:24] == b"\0" * 4 and written[0][24:] == b"\x07" * 136


def test_impossible_reset_is_logged_once(tmp_path):
    notes = []
    for _ in range(3):
        system.reset_display(str(tmp_path / "missing"), None, notes.append)
    assert len(notes) == 1


def test_log_accepts_bytes():
    system.log(b"\xc3\xa9chec")
    system.log(b"\xff")
    with open(system.LOG, encoding="utf-8") as f:
        text = f.read()
    assert u"échec" in text and "b'" not in text


def test_single_instance(tmp_path):
    pidfile = tmp_path / "pid"
    assert system.single_instance(str(pidfile))
    assert pidfile.read_text() == str(os.getpid())
    assert system.single_instance(str(pidfile))  # that process is not a monitor


def test_power_off(tmp_path):
    system.power_off(str(tmp_path))
    assert (tmp_path / ".offOrder").exists()
