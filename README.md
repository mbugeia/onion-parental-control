# Parental control for Onion OS

Bedtime and a daily play time limit for the **Miyoo Mini / Mini+** running
[Onion OS](https://github.com/OnionUI/Onion), behind a code made of button presses.

| Settings | Lock screen |
|---|---|
| ![Settings](docs/settings.png) | ![Lock screen](docs/lock.png) |

- **Bedtime**: the hours during which the console can be used.
- **Daily limit**: one duration for weekdays, another for the weekend. Only games count, not menus, music or videos
  (see [which games](#good-to-know)).
- **Fair warnings**: the game is paused and a message announces the end 10 minutes, then 2 minutes before.
- **Progress is kept**: the game is asked to save and quit, then the lock screen replaces the menu.
- **Extra time**: from the lock screen, parents can add a few minutes or unlock the console until tomorrow.
- **In your language**: the app follows the language selected in Onion. English and French for now,
  [more are welcome](#translating).

> [!WARNING]
> **This project was written entirely by [Claude](https://claude.com/claude-code), Anthropic's AI. No human has
> reviewed the code**, and it has had little testing: a short trial on one Miyoo Mini Plus with Onion 4.4.0-beta, and
> automated tests on a computer. It seems to work, but use it at your own risk, and back up your `Saves` folder
> first. Not tried on a console yet: the recovery code and turning off by itself when the lock screen is left alone.

## Install

1. Download the zip of the [latest release](../../releases/latest) and unzip it.
2. Copy the **`OnionParentalControl`** folder, found in `App`, into the `App` folder of your SD card.
3. On the console, open **Apps › Parental control** and choose your code: 6 to 8 button presses.
4. Write down the **recovery code**. It is shown only once and opens the settings if you forget yours.
5. Turn on the rules you want, then choose **Save and exit**.

**Update**: copy the folder again, replacing the files, then restart the console. Codes and settings are kept.

**Uninstall**: delete `App/OnionParentalControl`, then restart the console. You can also delete
`Saves/OnionParentalControl` (codes and settings) and `.tmp_update/startup/onion-parental-control.sh`.

**Both codes lost**: delete `Saves/OnionParentalControl/settings.json` from a computer and open the app again.

## Good to know

- It is made for a child, not against a hacker: anyone who puts the SD card in a computer can remove it.
- **Standalone emulators are not supported yet**: Nintendo DS (Drastic), ScummVM, OpenBOR, PICO-8, and the other
  emulators that do not use RetroArch. Their play time is not counted and they are not closed; the lock screen
  appears on return to the menu. RetroArch games, which are most of them, and native games from the Ports tab
  are supported.
- Everything relies on the console's clock: changing the date, with Onion's Clock app for example, resets the
  play time of the day.
- Some consoles have no built-in clock. Unless the time is set over Wi-Fi, Onion then moves it forward at every
  start (4 hours by default). Check that yours still shows the right time after a night turned off.
- The lock screen does not replace AdvanceMENU, Onion's alternative menu. Games are still closed.
- An app that is already open (Tweaks, a video...) is not interrupted. The lock screen appears on return to the menu.
- Native games from the Ports tab are closed without a warning.
- The code is stored as a salted hash, but it is short: do not reuse an important one.
- If something goes wrong, look at `.tmp_update/logs/onion-parental-control.log` on the SD card.

## Translating

Copy `App/OnionParentalControl/lang/en.json` to the name of Onion's own language file: `de.json` for `de.lang`,
`pt-BR.json` for `pt-BR.lang`. Translate the values and keep what is between braces. Missing texts are shown
in English. The tests check that every text fits on the screen and that the font has its characters.

## How it works

Onion runs `startup.sh` at boot, which starts a background **monitor** (`parental/monitor.py`). Every 30 seconds
it counts play time and applies the rules. When time is up, it sends `QUIT` to RetroArch, closes the menu, and
lets Onion start the lock screen as it would any app. No file of Onion is modified, except
`network_cmd_enable` in `retroarch.cfg` if it was turned off.

| File | Role |
|---|---|
| `parental/rules.py` | The rules, with no I/O |
| `parental/monitor.py` | The background monitor |
| `parental/ui.py`, `menus.py` | The screens (pygame) and their logic |
| `parental/system.py`, `games.py`, `retroarch.py` | Onion, the display and the running game |
| `parental/storage.py`, `codes.py`, `i18n.py` | Files, codes and languages |

The app runs on the **Python 2.7 and pygame 1.9** shipped with Onion, where `hashlib` and `random` do not work.
The tests run on Python 3:

```sh
pip install pytest pygame-ce
pytest
```

`tests/console/run.sh path/to/onion.pak` replays whole scenarios with the console's own Python and Onion's real
`runtime.sh`, in Docker.

Found a bug? Open an issue with your console model, your version of Onion and the log file mentioned above.

## License

[GPL-3.0](LICENSE), like Onion OS. This project is not affiliated with Onion or Miyoo.
