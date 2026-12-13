"""Draw the README screenshots: python tools/screenshots.py [language]"""
import copy
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "App/OnionParentalControl"))

import pygame  # noqa: E402

from parental import i18n, ui  # noqa: E402
from parental.menus import SettingsMenu  # noqa: E402
from parental.rules import DEFAULT_RULES, evaluate, new_day  # noqa: E402

pygame.init()
i18n.load(sys.argv[1] if len(sys.argv) > 1 else "en")
now = datetime(2026, 1, 5, 21, 0)
settings = copy.deepcopy(DEFAULT_RULES)
settings["bedtime"]["enabled"] = settings["limit"]["enabled"] = True
day = dict(new_day(now), seconds=35 * 60)
menu = SettingsMenu(settings, day, now)
menu.selection = 4
screens = {
    "settings": lambda s: ui.draw_menu(s, menu),
    "lock": lambda s: ui.draw_lock(s, evaluate(settings, day, now)),
    "unlock": lambda s: ui.draw_choices(s, ui.lock_choices(30), 0),
    "recovery": lambda s: ui.draw_recovery_code(s, ["UP", "A", "LEFT", "Y", "DOWN", "B", "RIGHT", "X"]),
}
for name, draw in screens.items():
    surface = pygame.Surface((ui.WIDTH, ui.HEIGHT))
    draw(surface)
    pygame.image.save(surface, str(ROOT / "docs" / (name + ".png")))
