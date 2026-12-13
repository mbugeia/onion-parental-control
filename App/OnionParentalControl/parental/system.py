# -*- coding: utf-8 -*-
"""Everything that touches Onion OS and the console."""
import fcntl
import io
import os
import struct
import subprocess
import time
from datetime import datetime

from .games import pids
from .i18n import t
from .storage import read_json, write_json

SDCARD = "/mnt/SDCARD"
SYSDIR = SDCARD + "/.tmp_update"
APP = SDCARD + "/App/OnionParentalControl"
DATA = SDCARD + "/Saves/OnionParentalControl"
RETROARCH_CFG = SDCARD + "/RetroArch/.retroarch/retroarch.cfg"
LOG = SYSDIR + "/logs/onion-parental-control.log"
MAX_LOG_SIZE = 200 * 1024
LOCK_COMMAND = u"cd %s; chmod a+x ./lock.sh; ./lock.sh" % APP
PANEL_SECONDS = 15
FRAMEBUFFER = "/dev/fb0"
FBIOGET_VSCREENINFO, FBIOPUT_VSCREENINFO, VSCREENINFO_SIZE = 0x4600, 0x4601, 160


def to_text(text):
    """traceback.format_exc() returns bytes in Python 2."""
    return text.decode("utf-8", "replace") if isinstance(text, bytes) else text


def log(text):
    text = to_text(text)
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > MAX_LOG_SIZE:
            os.rename(LOG, LOG + ".1")
        with io.open(LOG, "a", encoding="utf-8") as f:
            f.write(u"%s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text))
    except Exception:  # logging must never stop the monitor
        pass


def single_instance(pidfile):
    try:
        with open(pidfile) as f:
            pid = int(f.read().strip())
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            if b"parental.monitor" in f.read():
                return False
    except (IOError, OSError, ValueError):
        pass
    with open(pidfile, "w") as f:
        f.write(str(os.getpid()))
    return True


def set_timezone(path=SYSDIR + "/config/.tz"):
    """Onion gives its apps the time zone in this file, but not its startup scripts."""
    try:
        with open(path) as f:
            zone = f.read().strip()
    except (IOError, OSError):
        zone = ""
    os.environ["TZ"] = zone
    time.tzset()


def enable_network_commands(path=None):
    """RetroArch must accept network commands (Onion's default). Call it with no game running."""
    path = path or RETROARCH_CFG
    try:
        with open(path, "rb") as f:
            lines = f.read().splitlines()
        wanted = b'network_cmd_enable = "true"'
        if wanted in lines:
            return
        lines = [l for l in lines if l.split(b"=")[0].strip() != b"network_cmd_enable"]
        with open(path + ".tmp", "wb") as f:
            f.write(b"\n".join(lines + [wanted]) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        os.rename(path + ".tmp", path)
        log(u"RetroArch network commands enabled")
    except (IOError, OSError) as e:
        log(u"cannot enable RetroArch network commands: %r" % e)


def translate_app_entry(path=APP + "/config.json"):
    """Show the app in Onion's language in the Apps tab too."""
    config = read_json(path)
    texts = {"label": t("app.name"), "description": t("app.description")}
    if config is None or all(config.get(k) == v for k, v in texts.items()):
        return
    try:
        write_json(path, dict(config, **texts))
    except (IOError, OSError) as e:
        log(u"cannot translate the app entry: %r" % e)


def warn(text, send, popen=subprocess.Popen, sleep=time.sleep):
    """Pause the game and show an Onion panel, closed by the A button or after 15 s.

    RetroArch's own SHOW_MSG goes unnoticed: small print, 3 seconds. infoPanel draws
    straight to the framebuffer and leaves the terminal alone, so it cannot freeze the console.
    """
    env = dict(os.environ, LD_LIBRARY_PATH=os.environ.get("ONION_LD_LIBRARY_PATH", ""))
    for key in ("PYTHONHOME", "PYTHONPATH"):
        env.pop(key, None)
    send("PAUSE")
    try:
        sleep(0.3)
        args = [SYSDIR + "/bin/infoPanel", "--title", t("warning.title"),
                "--message", text.replace(u"\n", u"\\n")]  # infoPanel expects a literal \n
        panel = popen([a.encode("utf-8") for a in args], cwd=SYSDIR, env=env)
        for _ in range(PANEL_SECONDS * 5):
            if panel.poll() is not None:
                break
            sleep(0.2)
        else:
            panel.terminate()
            panel.wait()
    except OSError:
        send(u"SHOW_MSG " + text.replace(u"\n", u" "))
    finally:
        send("UNPAUSE")


_failures = set()


def reset_display(path=None, ioctl=fcntl.ioctl, note=None):
    """Display the first page of the framebuffer, the one pygame draws on.

    RetroArch uses triple buffering and may leave the display on page 2 or 3: our screen
    would then be invisible (black screen). Same job as display_reset() in Onion.
    """
    note, path = note or log, path or FRAMEBUFFER
    try:
        fd = os.open(path, os.O_RDWR)
        try:
            info = ioctl(fd, FBIOGET_VSCREENINFO, b"\0" * VSCREENINFO_SIZE)
            yoffset = struct.unpack("<I", info[20:24])[0]
            if yoffset:
                ioctl(fd, FBIOPUT_VSCREENINFO, info[:20] + b"\0" * 4 + info[24:])
                note(u"display reset (offset was %d)" % yoffset)
        finally:
            os.close(fd)
    except (IOError, OSError) as e:
        if path not in _failures:  # called on every refresh: one line is enough
            _failures.add(path)
            note(u"cannot reset the display: %r" % e)


def menu_visible():
    return bool(pids(b"MainUI") or pids(b"gameSwitcher"))


def _kill(name):
    subprocess.call(["killall", "-9", name])


def start_lock_screen(running=lambda name: bool(pids(name.encode("ascii"))), kill=_kill,
                      tmp="/tmp", sysdir=SYSDIR):
    """Close the menu; Onion's runtime.sh then starts the lock screen as it would an app.

    Do not draw over a paused menu: it keeps the terminal locked, and opening our screen
    then waits forever (frozen console).
    """
    if running("MainUI"):
        command = os.path.join(tmp, "cmd_to_run.sh")  # runtime.sh moves it to sysdir when MainUI exits
    elif running("gameSwitcher"):
        command = os.path.join(sysdir, "cmd_to_run.sh")  # replaces the game about to resume
        flag = os.path.join(sysdir, ".runGameSwitcher")
        if os.path.exists(flag):
            os.remove(flag)
    else:
        return
    with io.open(command, "w", encoding="utf-8") as f:
        f.write(LOCK_COMMAND)
    try:
        os.chmod(command, 0o755)
    except OSError:  # FAT: everything is already executable
        pass
    for name in ("MainUI", "gameSwitcher"):  # SIGKILL, as keymon does for MainUI
        kill(name)
    reset_display()


def power_off(tmp="/tmp"):
    """Ask runtime.sh to shut down; it does so when our screen closes."""
    open(os.path.join(tmp, ".offOrder"), "w").close()
