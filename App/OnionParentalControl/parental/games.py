# -*- coding: utf-8 -*-
"""Find and close the running game: RetroArch, or a native game from the Ports tab."""
import os
import signal

PORTS = "/mnt/SDCARD/Roms/PORTS/"
# quit() is called every 2 s or so; these are the calls that actually send something.
QUIT_ON_CALLS = (1, 6, 11)
FIRST_SIGTERM, SIGTERM_EVERY = 16, 30


def _running(proc):
    """(pid, command line) of every process, except stopped ones (state T: console asleep)."""
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        try:
            with open(os.path.join(proc, pid, "cmdline"), "rb") as f:
                command = f.read()
            with open(os.path.join(proc, pid, "stat"), "rb") as f:
                state = f.read().rsplit(b")", 1)[1].split()[0]
        except (IOError, OSError, IndexError):
            continue
        if state != b"T":
            yield int(pid), command


def pids(name, proc="/proc"):
    return [pid for pid, command in _running(proc) if name in command]


def native_ports(proc="/proc"):
    found = []
    for pid, _ in _running(proc):
        try:
            if os.readlink(os.path.join(proc, str(pid), "exe")).startswith(PORTS):
                found.append(pid)
        except OSError:
            pass
    return found


class Games(object):
    def __init__(self, retroarch, proc="/proc", kill=os.kill, warn=None):
        self.retroarch = retroarch
        self.proc = proc
        self.kill = kill
        self._warn = warn
        self._calls = 0

    def running(self):
        if pids(b"retroarch", self.proc) or native_ports(self.proc):
            return True
        self._calls = 0
        return False

    def warn(self, text):
        if pids(b"retroarch", self.proc):  # a native game cannot be paused
            self._warn(text)

    def quit(self):
        """Ask the game to close; return True if a request was really sent.

        QUIT first. If RetroArch ignores it, SIGTERM, which also saves the game. A second
        SIGTERM would make it exit without saving, so they are sent a minute apart.
        Never SIGKILL.
        """
        self._calls += 1
        n, targets = self._calls, []
        if n % 5 == 1:
            targets += native_ports(self.proc)
        retroarch = pids(b"retroarch", self.proc)
        sent = bool(retroarch) and n in QUIT_ON_CALLS
        if sent:
            self.retroarch.quit()
        elif n >= FIRST_SIGTERM and (n - FIRST_SIGTERM) % SIGTERM_EVERY == 0:
            targets += retroarch
        for pid in targets:
            try:
                self.kill(pid, signal.SIGTERM)
            except OSError:  # already closed
                pass
        return sent or bool(targets)
