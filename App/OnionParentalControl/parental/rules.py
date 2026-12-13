# -*- coding: utf-8 -*-
"""The rules: bedtime and daily limit. Pure logic, no I/O. Python 2.7 and 3."""
from __future__ import division

import copy
import math
from datetime import datetime, timedelta

FORMAT = "%Y-%m-%dT%H:%M:%S"
WARNING_THRESHOLDS = (2, 10)  # minutes before the end
WARNING_PERIOD = max(WARNING_THRESHOLDS) * 60
DEFAULT_EXTRA = 30  # minutes

DEFAULT_RULES = {
    "bedtime": {"enabled": False, "allowed_from": "08:00", "allowed_until": "20:30"},
    "limit": {"enabled": False, "weekday_min": 90, "weekend_min": 120},
}

ALLOWED, WARNING, BLOCKED = "ALLOWED", "WARNING", "BLOCKED"


class State(object):
    def __init__(self, type, minutes=None, reason=None, until=None):
        self.type = type
        self.minutes = minutes  # left before the block, when WARNING
        self.reason = reason    # "bedtime" or "limit"
        self.until = until      # end of the block, when BLOCKED

    def __repr__(self):
        return "State(%r, %r, %r, %r)" % (self.type, self.minutes, self.reason, self.until)


def _format(moment):
    return moment.strftime(FORMAT)


def _parse(text):
    if not text:
        return None
    try:
        return datetime.strptime(text, FORMAT)
    except (TypeError, ValueError):
        return None


def _minutes(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def _at(day, minutes):
    return datetime(day.year, day.month, day.day) + timedelta(minutes=minutes)


def _next_midnight(now):
    return _at(now, 0) + timedelta(days=1)


def new_day(now):
    return {"date": now.strftime("%Y-%m-%d"), "seconds": 0, "extra_s": 0,
            "extended_until": None, "unlocked_until": None}


def roll_over(day, now):
    """Reset the counter when the date changes, in either direction.

    An extension or unlock that is still running is kept.
    """
    if day.get("date") == now.strftime("%Y-%m-%d"):
        return day
    fresh = new_day(now)
    for key in ("extended_until", "unlocked_until"):
        end = _parse(day.get(key))
        if end and end > now:
            fresh[key] = day[key]
    return fresh


def _has_bedtime(bedtime):
    """The same start and end mean that the console is allowed all day long."""
    return bool(bedtime.get("enabled")) and _minutes(bedtime["allowed_from"]) != _minutes(bedtime["allowed_until"])


def _in_allowed_hours(bedtime, now):
    start, end = _minutes(bedtime["allowed_from"]), _minutes(bedtime["allowed_until"])
    t = now.hour * 60 + now.minute
    if end > start:
        return start <= t < end
    return t >= start or t < end  # the allowed hours span midnight


def _end_of_allowed_hours(bedtime, now):
    """End of the current allowed period (`now` must be inside it)."""
    start, end = _minutes(bedtime["allowed_from"]), _minutes(bedtime["allowed_until"])
    moment = _at(now, end)
    if end <= start and now.hour * 60 + now.minute >= start:
        moment += timedelta(days=1)
    return moment


def next_start(rules, now):
    start = _at(now, _minutes(rules["bedtime"]["allowed_from"]))
    return start if start >= now else start + timedelta(days=1)


def quota(rules, day, now):
    """Seconds of play allowed today, extra time included."""
    limit = rules["limit"]
    minutes = limit["weekend_min"] if now.weekday() >= 5 else limit["weekday_min"]
    return int(minutes) * 60 + int(day.get("extra_s") or 0)


def evaluate(rules, day, now):
    if unlocked_until(day, now):
        return State(ALLOWED)

    bedtime, limit = rules["bedtime"], rules["limit"]
    deadlines = []  # (seconds left, reason)

    if _has_bedtime(bedtime):
        extended = _parse(day.get("extended_until"))
        if extended and extended <= now:
            extended = None
        if _in_allowed_hours(bedtime, now):
            end = _end_of_allowed_hours(bedtime, now)
            if extended and extended > end:
                end = extended
        elif extended:
            end = extended
        else:
            return State(BLOCKED, reason="bedtime", until=next_start(rules, now))
        deadlines.append(((end - now).total_seconds(), "bedtime"))

    if limit.get("enabled"):
        left = quota(rules, day, now) - int(day.get("seconds") or 0)
        if left <= 0:
            midnight = _next_midnight(now)
            until = next_start(rules, midnight) if bedtime.get("enabled") else midnight
            return State(BLOCKED, reason="limit", until=until)
        deadlines.append((left, "limit"))

    if deadlines:
        seconds, reason = min(deadlines)
        if seconds <= WARNING_PERIOD:
            return State(WARNING, minutes=int(math.ceil(seconds / 60)), reason=reason)
    return State(ALLOWED)


def unlocked_until(day, now):
    """End of the current full unlock, or None."""
    end = _parse(day.get("unlocked_until"))
    return end if end and end > now else None


def add_extra_time(day, rules, now, minutes=DEFAULT_EXTRA):
    """Give more time: raises the daily limit and pushes bedtime back.

    Time played beyond the limit (during an unlock, say) is forgiven: the extra time
    would otherwise be used up already, and the console would stay locked.
    """
    result = copy.deepcopy(day)
    exceeded = 0
    if rules["limit"].get("enabled"):
        exceeded = max(0, int(day.get("seconds") or 0) - quota(rules, day, now))
    result["extra_s"] = int(result.get("extra_s") or 0) + exceeded + minutes * 60
    extended = _parse(result.get("extended_until"))
    start = max(extended, now) if extended else now
    result["extended_until"] = _format(start + timedelta(minutes=minutes))
    return result


def unlock(day, rules, now):
    """Suspend every rule until the next allowed hours, or midnight without a bedtime."""
    result = copy.deepcopy(day)
    end = next_start(rules, now) if rules["bedtime"].get("enabled") else _next_midnight(now)
    result["unlocked_until"] = _format(end)
    return result


def due_warning(state, already):
    """Threshold (in minutes) to announce now, or None.

    Only the closest one counts: with 1 minute left, "10 minutes" is no longer due.
    """
    if state.minutes is None:
        return None
    threshold = min([n for n in WARNING_THRESHOLDS if state.minutes <= n] or [None])
    return None if threshold in already else threshold
