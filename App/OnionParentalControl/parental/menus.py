# -*- coding: utf-8 -*-
"""Screen models, without pygame: code entry and settings menu."""
from .codes import BUTTONS, MAX_LENGTH
from .i18n import clock, duration, t
from .rules import DEFAULT_EXTRA, add_extra_time, quota, unlock, unlocked_until

STEP = 15
MIN_DURATION, MAX_DURATION = 1, 240

# (key, kind); the label is the text "menu.<key>"
LINES = [
    ("bedtime", "switch"),
    ("allowed_from", "clock"),
    ("allowed_until", "clock"),
    ("limit", "switch"),
    ("weekday", "duration"),
    ("weekend", "duration"),
    ("extra", "action"),
    ("unlock", "action"),
    ("code", "action"),
    ("save", "action"),
]

# key -> (section, field) in the settings
FIELDS = {
    "bedtime": ("bedtime", "enabled"), "allowed_from": ("bedtime", "allowed_from"),
    "allowed_until": ("bedtime", "allowed_until"), "limit": ("limit", "enabled"),
    "weekday": ("limit", "weekday_min"), "weekend": ("limit", "weekend_min"),
}

# button -> new value in minutes: next round quarter of an hour, or one minute
ADJUST = {
    "RIGHT": lambda v: (v // STEP + 1) * STEP, "LEFT": lambda v: (v - 1) // STEP * STEP,
    "X": lambda v: v + 1, "Y": lambda v: v - 1,
}


def adjust_duration(minutes, button):
    return min(MAX_DURATION, max(MIN_DURATION, ADJUST[button](minutes)))


class CodeEntry(object):
    def __init__(self):
        self.sequence = []

    def press(self, button):
        if button in BUTTONS:
            if len(self.sequence) < MAX_LENGTH:
                self.sequence.append(button)
        elif button == "SELECT":
            self.sequence = self.sequence[:-1]
        elif button == "START":
            return "CONFIRM"
        elif button == "MENU":
            return "CANCEL"
        return None


class SettingsMenu(object):
    def __init__(self, settings, day, now):
        self.settings = settings
        self.day = day
        self.now = now
        self.selection = 0
        self.extra_min = DEFAULT_EXTRA

    def lines(self):
        return [(t("menu." + key), self._value(key, kind)) for key, kind in LINES]

    def _value(self, key, kind):
        if key == "unlock":
            return t("yes") if unlocked_until(self.day, self.now) else t("no")
        if key == "extra":
            return duration(self.extra_min)
        if kind == "action":
            return u""
        section, field = FIELDS[key]
        value = self.settings[section][field]
        if kind == "switch":
            return t("yes") if value else t("no")
        if kind == "clock":
            h, m = value.split(":")
            return clock(int(h), int(m))
        return duration(int(value))

    def summary(self):
        played = int(self.day.get("seconds") or 0)
        end = unlocked_until(self.day, self.now)
        if end:
            left = t("menu.unlocked", time=clock(end.hour, end.minute))
        elif self.settings["limit"].get("enabled"):
            left = duration(max(0, quota(self.settings, self.day, self.now) - played) // 60)
        else:
            left = t("menu.unlimited")
        return [(t("menu.played"), duration(played // 60)), (t("menu.left"), left)]

    def press(self, button):
        key, kind = LINES[self.selection]
        if button == "UP":
            self.selection = (self.selection - 1) % len(LINES)
        elif button == "DOWN":
            self.selection = (self.selection + 1) % len(LINES)
        elif button == "B":
            return "CANCEL"
        elif kind == "switch" and button in ("LEFT", "RIGHT", "A"):
            section, field = FIELDS[key]
            self.settings[section][field] = not self.settings[section][field]
            self._drop_exceptions()
        elif kind in ("clock", "duration") and button in ADJUST:
            self._change(key, kind, button)
        elif key == "extra" and button in ADJUST:
            self.extra_min = adjust_duration(self.extra_min, button)
        elif key == "unlock" and button in ("LEFT", "RIGHT", "A"):
            self._toggle_unlock()
        elif key == "extra" and button == "A":
            self.day = add_extra_time(self.day, self.settings, self.now, self.extra_min)
        elif key == "code" and button == "A":
            return "CHANGE_CODE"
        elif key == "save" and button == "A":
            return "SAVE"
        return None

    def _change(self, key, kind, button):
        section, field = FIELDS[key]
        value = self.settings[section][field]
        if kind == "clock":
            h, m = value.split(":")
            total = ADJUST[button](int(h) * 60 + int(m)) % (24 * 60)
            self.settings[section][field] = "%02d:%02d" % (total // 60, total % 60)
        else:
            self.settings[section][field] = adjust_duration(int(value), button)
        self._drop_exceptions()

    def _drop_exceptions(self):
        """A rule the parents have just changed must apply right away."""
        self.day = dict(self.day, unlocked_until=None, extended_until=None)

    def _toggle_unlock(self):
        if unlocked_until(self.day, self.now):
            self.day = dict(self.day, unlocked_until=None)
        else:
            self.day = unlock(self.day, self.settings, self.now)
