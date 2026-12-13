# -*- coding: utf-8 -*-
"""Tolerant reads and atomic writes of the settings and of the daily counter."""
import copy
import io
import json
import os

from .codes import matches
from .rules import DEFAULT_RULES, new_day, roll_over

SETTINGS = "settings.json"
DAY = "day.json"


def read_json(path):
    """The JSON object in this file, or None if it is missing or unreadable."""
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (IOError, OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_json(path, data):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    tmp = "%s.%d.tmp" % (path, os.getpid())  # one name per process: the monitor and the app both write
    with open(tmp, "w") as f:
        f.write(json.dumps(data, indent=1, sort_keys=True))
        f.flush()
        os.fsync(f.fileno())
    os.rename(tmp, path)


def load_settings(folder):
    """None if the file is missing or unreadable: no restriction applies then."""
    data = read_json(os.path.join(folder, SETTINGS))
    if data is None:
        return None
    settings = copy.deepcopy(DEFAULT_RULES)
    for key in DEFAULT_RULES:
        if isinstance(data.get(key), dict):
            settings[key].update(data[key])
    settings["parent_code"] = data.get("parent_code")
    settings["recovery_code"] = data.get("recovery_code")
    return settings


def settings_unreadable(folder):
    return os.path.exists(os.path.join(folder, SETTINGS)) and load_settings(folder) is None


def save_settings(folder, settings):
    write_json(os.path.join(folder, SETTINGS), settings)


def load_day(folder, now):
    data = read_json(os.path.join(folder, DAY))
    day = new_day(now)
    if data is None:
        return day
    day.update(data)
    try:
        day["seconds"] = int(day["seconds"])
        day["extra_s"] = int(day["extra_s"])
    except (TypeError, ValueError):
        return new_day(now)
    return roll_over(day, now)


def save_day(folder, day):
    write_json(os.path.join(folder, DAY), day)


def code_accepted(settings, sequence):
    return (matches(sequence, settings.get("parent_code"))
            or matches(sequence, settings.get("recovery_code")))
