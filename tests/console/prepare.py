# Runs under the console's Python: writes the settings a scenario starts from.
import datetime
import json
import sys
import time

from parental.codes import hash_code
from parental.storage import save_settings, write_json

DATA = "/mnt/SDCARD/Saves/OnionParentalControl"


def clock(minutes):
    return (datetime.datetime.now() + datetime.timedelta(minutes=minutes)).strftime("%H:%M")


game = sys.argv[1] == "game"
save_settings(DATA, {
    "bedtime": {"enabled": not game, "allowed_from": clock(120), "allowed_until": clock(-5)},
    "limit": {"enabled": game, "weekday_min": 15, "weekend_min": 15},
    "parent_code": hash_code("A B X Y L R".split()), "recovery_code": None})
if game:  # 12 seconds left
    write_json(DATA + "/day.json", {"date": time.strftime("%Y-%m-%d"), "seconds": 888, "extra_s": 0,
                                    "extended_until": None, "unlocked_until": None})
