# -*- coding: utf-8 -*-
"""The monitor: counts play time, warns, closes the game, locks the menu."""
import time
import traceback
from datetime import datetime

from .i18n import load as load_language, plural
from .rules import BLOCKED, WARNING, due_warning, evaluate
from .storage import load_day, load_settings, save_day, settings_unreadable

INTERVAL = 30
FAST = 2  # while blocked: act before a closed game can be started again
SAVE_EVERY = 60


class Monitor(object):
    def __init__(self, folder, clock, games, menu_visible, lock, log):
        self.folder = folder
        self.clock = clock
        self.games = games
        self.menu_visible = menu_visible
        self.lock = lock
        self.log = log
        self._last_tick = None
        self._unsaved = 0
        self._last_save = None
        self._type = None
        self._warned = set()
        self._warned_for = None
        self._unreadable_logged = False
        self._was_playing = False

    def tick(self):
        try:
            self._tick()
        except Exception:
            self.log(traceback.format_exc())

    def _tick(self):
        now = self.clock()
        last, self._last_tick = self._last_tick, now
        settings = load_settings(self.folder)
        if settings is None:
            if not self._unreadable_logged and settings_unreadable(self.folder):
                self.log(u"settings.json is unreadable: no restriction applies")
                self._unreadable_logged = True
            return

        playing = self.games.running()
        was_playing, self._was_playing = self._was_playing, playing
        if playing and last is not None:
            elapsed = (now - last).total_seconds()
            if elapsed > 0:
                self._unsaved += int(min(elapsed, 2 * INTERVAL))  # the clock may jump

        day = load_day(self.folder, now)
        day["seconds"] += self._unsaved
        state = evaluate(settings, day, now)

        if (day["date"], state.reason) != self._warned_for:
            self._warned_for, self._warned = (day["date"], state.reason), set()

        if state.type == WARNING and playing and was_playing:  # not while the game is loading
            threshold = due_warning(state, self._warned)
            if threshold is not None:
                self._warned.add(threshold)
                self.log(u"%s: warning, %d min left" % (state.reason, state.minutes))
                load_language()  # it may have changed since the console was started
                self.games.warn(plural("warning." + state.reason, state.minutes))
        elif state.type == BLOCKED:
            if playing:
                if self.games.quit():
                    self.log(u"%s: closing the game" % state.reason)
            elif self.menu_visible():
                # Save first: the lock screen reads the counter, and the parents may add
                # extra time that must not be overwritten afterwards.
                self._save(day, now)
                self._type = state.type
                self.log(u"%s: lock screen" % state.reason)
                self.lock()
                return

        changed, self._type = state.type != self._type, state.type
        if (changed or self._last_save is None
                or abs((now - self._last_save).total_seconds()) >= SAVE_EVERY):
            self._save(day, now)

    def _save(self, day, now):
        save_day(self.folder, day)
        self._unsaved = 0
        self._last_save = now

    def next_delay(self):
        return FAST if self._type == BLOCKED else INTERVAL

    def run(self):
        while True:
            self.tick()
            time.sleep(self.next_delay())


def main():
    from . import retroarch, system
    from .games import Games

    if not system.single_instance("/tmp/onion-parental-control.pid"):
        return

    def clock():  # read every time: the time zone may change while we run
        system.set_timezone()
        return datetime.now()

    Monitor(system.DATA, clock=clock,
            games=Games(retroarch, warn=lambda text: system.warn(text, retroarch.send)),
            menu_visible=system.menu_visible, lock=system.start_lock_screen,
            log=lambda text: system.log(u"monitor: " + system.to_text(text))).run()


if __name__ == "__main__":
    main()
