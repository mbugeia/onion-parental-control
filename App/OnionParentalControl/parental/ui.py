# -*- coding: utf-8 -*-
"""pygame screens: code entry, lock screen, first-time setup, settings.

Uses only the API shared by pygame 1.9 (Onion) and pygame 2 (tests on a computer).
Usage: python -m parental.ui --mode settings|lock [--folder DIR]
"""
from __future__ import print_function

import copy
import signal
import sys
import time
from datetime import datetime

import pygame

from . import i18n
from .codes import hash_code, is_valid, new_recovery_code
from .i18n import clock, t
from .menus import ADJUST, CodeEntry, SettingsMenu, adjust_duration
from .rules import BLOCKED, DEFAULT_EXTRA, DEFAULT_RULES, add_extra_time, evaluate, unlock
from .storage import code_accepted, load_day, load_settings, save_day, save_settings

WIDTH, HEIGHT = 640, 480
NIGHT, SUN, WHITE, MIST, CHERRY = (29, 36, 82), (255, 194, 60), (255, 255, 255), (238, 243, 251), (239, 79, 91)
LOCK_TIMEOUT = 3 * 60  # seconds without any button before the console is turned off
OPEN_TIMEOUT = 15

# Keys sent by the Miyoo Mini buttons under Onion.
KEYS = {
    pygame.K_UP: "UP", pygame.K_DOWN: "DOWN", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT",
    pygame.K_SPACE: "A", pygame.K_LCTRL: "B", pygame.K_LSHIFT: "X", pygame.K_LALT: "Y",
    pygame.K_e: "L", pygame.K_t: "R", pygame.K_RETURN: "START", pygame.K_RCTRL: "SELECT",
    pygame.K_ESCAPE: "MENU",
}

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def write(surface, text, size, color, x, y, center=False):
    image = font(size).render(text, True, color)
    if center:
        x = (surface.get_width() - image.get_width()) // 2
    surface.blit(image, (x, y))


def lock_texts(state):
    if state.reason == "bedtime":
        time_ = clock(state.until.hour, state.until.minute)
        return t("lock.bedtime.title"), t("lock.bedtime.detail", time=time_)
    return t("lock.limit.title"), t("lock.limit.detail")


def draw_lock(surface, state):
    title, detail = lock_texts(state)
    surface.fill(NIGHT)
    pygame.draw.circle(surface, SUN, (WIDTH // 2, 140), 50)
    pygame.draw.circle(surface, NIGHT, (WIDTH // 2 + 22, 125), 44)
    write(surface, title, 48, WHITE, 0, 230, center=True)
    write(surface, detail, 32, SUN, 0, 290, center=True)
    write(surface, t("lock.parents"), 24, MIST, 0, 430, center=True)


def draw_code_entry(surface, title, entry, error=None):
    surface.fill(NIGHT)
    write(surface, title, 44, WHITE, 0, 70, center=True)
    write(surface, u" ".join(u"*" for _ in entry.sequence) or u"_", 48, SUN, 0, 190, center=True)
    if error:
        write(surface, error, 30, CHERRY, 0, 280, center=True)
    write(surface, t("code.help"), 22, MIST, 0, 430, center=True)


def button_label(button):
    return u"%s" % button if len(button) == 1 else t("button." + button)


def draw_recovery_code(surface, code):
    surface.fill(NIGHT)
    write(surface, t("recovery.title"), 44, WHITE, 0, 40, center=True)
    for i, button in enumerate(code):  # two rows of four, each numbered
        x, y = 40 + (i % 4) * 145, 130 + (i // 4) * 80
        write(surface, u"%d." % (i + 1), 24, MIST, x, y + 8)
        write(surface, button_label(button), 38, SUN, x + 26, y)
    write(surface, t("recovery.detail"), 30, WHITE, 0, 310, center=True)
    write(surface, t("recovery.use"), 26, MIST, 0, 350, center=True)
    write(surface, t("recovery.help"), 22, MIST, 0, 430, center=True)


def draw_menu(surface, menu):
    surface.fill(NIGHT)
    y = 16
    for label, value in menu.summary():
        write(surface, t("menu.summary", label=label, value=value), 26, SUN, 24, y)
        y += 28
    y += 8
    for i, (label, value) in enumerate(menu.lines()):
        color = WHITE
        if i == menu.selection:
            pygame.draw.rect(surface, SUN, (12, y - 4, WIDTH - 24, 32))
            color = NIGHT
        write(surface, label, 28, color, 24, y)
        if value:
            image = font(28).render(u"< %s >" % value, True, color)
            surface.blit(image, (WIDTH - 24 - image.get_width(), y))
        y += 34
    write(surface, t("menu.help"), 20, MIST, 0, HEIGHT - 24, center=True)


def lock_choices(minutes):
    return [t("choice.extra", n=minutes), t("choice.unlock"), t("choice.settings")]


def draw_choices(surface, choices, selection):
    surface.fill(NIGHT)
    write(surface, t("choice.title"), 40, WHITE, 0, 80, center=True)
    y = 180
    for i, text in enumerate(choices):
        if i == selection:
            pygame.draw.rect(surface, SUN, (80, y - 6, WIDTH - 160, 44))
        if i == selection == 0:  # this duration can be adjusted
            text = u"<  %s  >" % text
        write(surface, text, 34, NIGHT if i == selection else WHITE, 0, y, center=True)
        y += 60
    write(surface, t("choice.help"), 22, MIST, 0, 430, center=True)


class Screen(object):
    """The window, and button presses with an optional timeout."""

    def __init__(self, reset_display=lambda: None):
        self.reset_display = reset_display
        pygame.init()
        pygame.mouse.set_visible(False)
        # Waiting for the terminal may never end. Better to die (the menu comes back and
        # the monitor tries again) than to freeze the console.
        signal.alarm(OPEN_TIMEOUT)
        self.surface = pygame.display.set_mode((WIDTH, HEIGHT))
        signal.alarm(0)
        self.reset_display()

    def show(self):
        pygame.display.flip()
        self.reset_display()

    def button(self, timeout=None):
        """The next button pressed, or None after `timeout` seconds."""
        start = time.time()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key in KEYS:
                    return KEYS[event.key]
                if event.type == pygame.QUIT:
                    return "MENU"
            if timeout is not None and time.time() - start > timeout:
                return None
            time.sleep(0.03)


def enter_code(screen, title, timeout=None, error=None):
    """The sequence entered, or None if cancelled or left alone."""
    entry = CodeEntry()
    while True:
        draw_code_entry(screen.surface, title, entry, error)
        screen.show()
        button = screen.button(timeout)
        result = "CANCEL" if button is None else entry.press(button)
        if result == "CANCEL":
            return None
        if result == "CONFIRM":
            return entry.sequence


def check_code(screen, settings, timeout=None):
    for attempt in range(3):
        sequence = enter_code(screen, t("code.enter"), timeout, t("code.wrong") if attempt else None)
        if sequence is None:
            return False
        if code_accepted(settings, sequence):
            return True
    return False


def choose_new_code(screen):
    """The hash of a new code entered twice, or None if cancelled."""
    error = None
    while True:
        sequence = enter_code(screen, t("code.new"), error=error)
        if sequence is None:
            return None
        if not is_valid(sequence):
            error = t("code.invalid")
            continue
        repeated = enter_code(screen, t("code.repeat"))
        if repeated == sequence:
            return hash_code(sequence)
        error = t("code.mismatch")


def first_setup(screen, folder):
    """Create the settings, with every rule off. Return them, or None if cancelled."""
    parent_code = choose_new_code(screen)
    if parent_code is None:
        return None
    recovery = new_recovery_code()
    draw_recovery_code(screen.surface, recovery)
    screen.show()
    while True:
        button = screen.button()
        if button == "MENU":
            return None
        if button == "START":
            break
    settings = copy.deepcopy(DEFAULT_RULES)
    settings.update(parent_code=parent_code, recovery_code=hash_code(recovery))
    save_settings(folder, settings)
    return settings


def choose_unlock(screen, timeout=None):
    """(choice number or None if cancelled, minutes to add)."""
    selection, minutes = 0, DEFAULT_EXTRA
    while True:
        choices = lock_choices(minutes)
        draw_choices(screen.surface, choices, selection)
        screen.show()
        button = screen.button(timeout)
        if button is None or button == "B":
            return None, minutes
        if button in ("UP", "DOWN"):
            selection = (selection + (1 if button == "DOWN" else -1)) % len(choices)
        elif selection == 0 and button in ADJUST:
            minutes = adjust_duration(minutes, button)
        elif button in ("A", "START"):
            return selection, minutes


def settings_menu(screen, folder, settings):
    now = datetime.now()
    menu = SettingsMenu(settings, load_day(folder, now), now)
    while True:
        draw_menu(screen.surface, menu)
        screen.show()
        result = menu.press(screen.button())
        if result == "CANCEL":
            return
        if result == "CHANGE_CODE":
            new_code = choose_new_code(screen)
            if new_code is not None:
                menu.settings["parent_code"] = new_code
        if result == "SAVE":
            save_settings(folder, menu.settings)
            # Read the counter again: the monitor may have updated it in the meantime.
            day = load_day(folder, datetime.now())
            for key in ("extra_s", "extended_until", "unlocked_until"):
                day[key] = menu.day.get(key)
            save_day(folder, day)
            return


def run_settings(screen, folder):
    settings = load_settings(folder)
    if settings is None:
        settings = first_setup(screen, folder)
    elif not check_code(screen, settings):
        return
    if settings is not None:
        settings_menu(screen, folder, settings)


def run_lock(screen, folder, power_off):
    while True:
        settings = load_settings(folder)
        if settings is None:
            return
        now = datetime.now()
        day = load_day(folder, now)
        state = evaluate(settings, day, now)
        if state.type != BLOCKED:
            return
        draw_lock(screen.surface, state)
        screen.show()
        if screen.button(LOCK_TIMEOUT) is None:
            power_off()
            return
        if not check_code(screen, settings, LOCK_TIMEOUT):
            continue
        choice, minutes = choose_unlock(screen, LOCK_TIMEOUT)
        now = datetime.now()
        if choice == 0:
            save_day(folder, add_extra_time(day, settings, now, minutes))
        elif choice == 1:
            save_day(folder, unlock(day, settings, now))
        elif choice == 2:
            settings_menu(screen, folder, settings)


def main(argv=None):
    from . import system
    argv = sys.argv[1:] if argv is None else argv
    mode = argv[argv.index("--mode") + 1] if "--mode" in argv else "settings"
    folder = argv[argv.index("--folder") + 1] if "--folder" in argv else system.DATA
    system.set_timezone()
    i18n.load()
    if mode == "settings":
        system.enable_network_commands()
        system.translate_app_entry()
    screen = Screen(system.reset_display)
    system.log(u"screen opened: " + mode)
    try:
        if mode == "lock":
            run_lock(screen, folder, system.power_off)
        else:
            run_settings(screen, folder)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
