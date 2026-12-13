import copy
from datetime import datetime

from parental.rules import (ALLOWED, BLOCKED, DEFAULT_RULES, WARNING, State, add_extra_time,
                            due_warning, evaluate, new_day, roll_over, unlock)

NOW = datetime(2026, 12, 23, 15, 0)  # a Wednesday


def rules(bedtime=False, limit=False, start="08:00", end="20:30", weekday=90, weekend=120):
    r = copy.deepcopy(DEFAULT_RULES)
    r["bedtime"].update(enabled=bedtime, allowed_from=start, allowed_until=end)
    r["limit"].update(enabled=limit, weekday_min=weekday, weekend_min=weekend)
    return r


def at(h, m, day=23):
    return datetime(2026, 12, day, h, m)


def played(seconds, now=NOW):
    return dict(new_day(now), seconds=seconds)


def test_everything_is_allowed_by_default():
    assert evaluate(DEFAULT_RULES, played(99999), NOW).type == ALLOWED


def test_bedtime_blocks_after_the_end():
    s = evaluate(rules(bedtime=True), new_day(NOW), at(20, 31))
    assert (s.type, s.reason, s.until) == (BLOCKED, "bedtime", at(8, 0, 24))


def test_bedtime_blocks_before_the_start():
    s = evaluate(rules(bedtime=True), new_day(NOW), at(7, 59))
    assert (s.type, s.until) == (BLOCKED, at(8, 0))


def test_warning_before_bedtime():
    s = evaluate(rules(bedtime=True), new_day(NOW), at(20, 21))
    assert (s.type, s.minutes, s.reason) == (WARNING, 9, "bedtime")


def test_weekday_limit():
    s = evaluate(rules(limit=True), played(5400), NOW)
    assert (s.type, s.reason) == (BLOCKED, "limit")
    s = evaluate(rules(limit=True), played(5399), NOW)
    assert (s.type, s.minutes) == (WARNING, 1)


def test_weekend_limit():
    saturday = datetime(2026, 12, 26, 15, 0)
    assert evaluate(rules(limit=True), played(5400, saturday), saturday).type == ALLOWED


def test_allowed_hours_spanning_midnight():
    r = rules(bedtime=True, start="07:00", end="00:30")
    assert evaluate(r, new_day(at(0, 21)), at(0, 21)).type == WARNING
    s = evaluate(r, new_day(at(0, 31)), at(0, 31))
    assert (s.type, s.until) == (BLOCKED, at(7, 0))
    assert evaluate(r, new_day(at(23, 0)), at(23, 0)).type == ALLOWED


def test_same_start_and_end_means_no_bedtime():
    r = rules(bedtime=True, start="08:00", end="08:00")
    for now in (at(7, 55), at(8, 0), at(20, 0)):
        assert evaluate(r, new_day(now), now).type == ALLOWED


def test_extra_time_pushes_bedtime_back():
    r = rules(bedtime=True)
    day = add_extra_time(new_day(NOW), r, at(20, 31))
    assert evaluate(r, day, at(21, 0)).type != BLOCKED
    assert evaluate(r, day, at(21, 1)).type == BLOCKED


def test_extra_time_raises_the_limit():
    r = rules(limit=True)
    day = add_extra_time(played(5400), r, NOW)
    assert evaluate(r, dict(day, seconds=5400 + 1799), NOW).type == WARNING
    assert evaluate(r, dict(day, seconds=5400 + 1800), NOW).type == BLOCKED


def test_extra_time_adds_up():
    r = rules(limit=True)
    day = add_extra_time(add_extra_time(new_day(NOW), r, NOW, 10), r, NOW, 20)
    assert day["extra_s"] == 1800 and day["extended_until"] == "2026-12-23T15:30:00"


def test_extra_time_counts_from_now_when_the_limit_is_already_exceeded():
    """3 h played during an unlock, for a limit of 1 h 30: +30 min must really give 30 minutes."""
    r = rules(limit=True)
    day = add_extra_time(played(3 * 3600), r, NOW, 30)
    assert evaluate(r, dict(day, seconds=3 * 3600 + 1799), NOW).type == WARNING
    assert evaluate(r, dict(day, seconds=3 * 3600 + 1800), NOW).type == BLOCKED
    assert add_extra_time(played(3 * 3600), rules(), NOW, 30)["extra_s"] == 1800  # no limit to exceed


def test_unlock_until_the_morning():
    r = rules(bedtime=True, limit=True)
    day = unlock(new_day(NOW), r, at(21, 0))
    assert day["unlocked_until"] == "2026-12-24T08:00:00"
    assert evaluate(r, day, at(23, 59)).type == ALLOWED
    assert evaluate(r, roll_over(day, at(7, 59, 24)), at(7, 59, 24)).type == ALLOWED


def test_counter_resets_when_the_date_changes_either_way():
    day = played(999)
    assert roll_over(day, at(10, 0))["seconds"] == 999
    assert roll_over(day, at(10, 0, 24))["seconds"] == 0
    assert roll_over(day, datetime(2026, 1, 1, 10, 0))["seconds"] == 0


def test_each_warning_threshold_is_due_once():
    def left(minutes):
        return State(WARNING, minutes)
    assert due_warning(left(9), set()) == 10
    assert due_warning(left(9), {10}) is None
    assert due_warning(left(2), {10}) == 2
    assert due_warning(left(1), set()) == 2
    assert due_warning(State(ALLOWED), set()) is None
