import os
import signal

import pytest

from parental import games
from parental.games import Games, pids


class Proc(object):
    def __init__(self, root):
        self.root = root
        self.sent = []

    def add(self, pid, command, state="S", exe=None):
        d = self.root / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(command)
        (d / "stat").write_text("%d (na) me) %s 1 2" % (pid, state))
        if exe:
            os.symlink(exe, str(d / "exe"))

    def quit(self):
        self.sent.append("QUIT")

    def kill(self, pid, sig):
        assert sig == signal.SIGTERM
        self.sent.append(pid)

    def games(self, warn=None):
        return Games(self, str(self.root), self.kill, warn)


@pytest.fixture
def proc(tmp_path):
    return Proc(tmp_path)


def test_stopped_processes_are_ignored(proc):
    proc.add(10, b"./retroarch\x00-v")
    proc.add(11, b"./retroarch\x00-v", state="T")
    assert pids(b"retroarch", str(proc.root)) == [10]


def test_detects_retroarch_and_native_ports(proc):
    g = proc.games()
    proc.add(5, b"MainUI")
    assert not g.running()
    proc.add(6, b"./2048", exe=games.PORTS + "Games/2048/2048")
    assert g.running()


def test_retroarch_gets_quit_then_spaced_sigterms(proc):
    proc.add(10, b"retroarch")
    g = proc.games()
    calls = [g.quit() for _ in range(50)]
    assert [i + 1 for i, sent in enumerate(calls) if sent] == [1, 6, 11, 16, 46]
    assert proc.sent == ["QUIT"] * 3 + [10, 10]


def test_calls_start_over_with_the_next_game(proc):
    proc.add(10, b"retroarch")
    g = proc.games()
    g.quit()
    (proc.root / "10" / "cmdline").write_bytes(b"MainUI")
    assert not g.running()
    (proc.root / "10" / "cmdline").write_bytes(b"retroarch")
    assert g.quit() and proc.sent == ["QUIT", "QUIT"]


def test_native_port_gets_sigterm_and_no_warning(proc):
    proc.add(6, b"./2048", exe=games.PORTS + "2048")
    warnings = []
    g = proc.games(warnings.append)
    g.warn("soon")
    assert g.quit() and proc.sent == [6] and warnings == []
    proc.add(10, b"retroarch")
    g.warn("soon")
    assert warnings == ["soon"]
