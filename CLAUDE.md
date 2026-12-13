# Onion parental control

Bedtime and daily play time limit for Onion OS (Miyoo Mini / Mini+). Start with `README.md`: features, layout, limits.

## Rules
- Everything in the repository is in **English**. Texts shown to users live in `App/OnionParentalControl/lang/*.json`,
  with English as the fallback. Add every new key to `en.json`, and to `fr.json`.
- `parental/` runs on **Python 2.7 + pygame 1.9**: no f-strings, annotations or `pathlib`. `hashlib`, `hmac` and
  `random` fail on the console (libssl is missing), hence `sha256.py` and `os.urandom`.
- Test first. `tests/` runs on a computer; before releasing, also run `tests/console/run.sh` (the console's real Python).
- Never use SIGKILL on RetroArch: the game must be able to save. A second SIGTERM makes it exit without saving.
- Button names (`UP`, `A`...) are part of the stored hashes: renaming one invalidates existing codes.
- This repository is meant to be public: nothing personal in files or commits.

## Commands
```sh
uv run --no-project --with pytest --with pygame-ce pytest -q
uv run --no-project --with pygame-ce python tools/screenshots.py [language]
tests/console/run.sh path/to/onion.pak [setup|menu|switcher|game]   # Docker, 7z
```

## Lessons learned on a real console
Each of these was a bug. Keep the matching comments and tests.
- **Never draw over a paused MainUI**: it keeps the terminal locked, and `pygame.display.set_mode` waits forever
  (frozen console). Write `cmd_to_run.sh`, kill the menu, and let `runtime.sh` start the lock screen. The file goes in
  `/tmp` when MainUI is running, and in `.tmp_update` for gameSwitcher.
- **RetroArch leaves the framebuffer on another page** (triple buffering): our screen is then black. Reset `yoffset`
  when opening and at every refresh, as Onion's `display_reset()` does.
- **A closed game can be restarted within 5 s**: poll every 2 s while blocked, every 30 s otherwise.
- **`SHOW_MSG` goes unnoticed** (small print, 3 s): pause the game and use Onion's `infoPanel`, which draws straight to
  the framebuffer. It needs Onion's own `LD_LIBRARY_PATH` and a literal `\n` in its message.
- **No warning while a game is loading**: only if it was already running at the previous tick.
- An unlock still running used to hide new rules: changing a rule cancels it, and the menu shows it.
- Apps get `TZ` from `.tmp_update/config/.tz`; startup scripts do not.
- Creating `/tmp/.offOrder` asks `runtime.sh` to shut down. A process in state T is a sleeping console.
- Onion's language is `language` in `/mnt/SDCARD/system.json`, for example `fr.lang`.

## Known limits
- Standalone emulators (`Emu/NDS`, some of `RApp/`) are neither counted nor closed: `Games` only knows RetroArch and
  `Roms/PORTS`. Before adding them, check on a console whether each one saves on SIGTERM and whether `infoPanel` shows
  over it.

## Releasing
Set the same version in `pyproject.toml` and `CHANGELOG.md`, then push the tag `v<version>`. The `release` workflow
runs the tests and prepares a **draft** release with the zip.

## Not verified on a console yet
A short trial on a Miyoo Mini Plus (2026-12-13) went well: French detected, both rules lock,
game closed with its progress kept, no error in the log.
Still to check:
- Opening the lock screen or the settings with the recovery code.
- Play time while the console is asleep; shutdown after 3 minutes on the lock screen; uninstalling.
- L, L2 and R2 in codes; native Ports games; the Miyoo Mini V4 (752x560 screen); consoles without a built-in clock.

## Similar projects
- [GuardianPlay](https://github.com/mkl159/guardianplay-onion) (MIT): daily timer and 4-digit PIN. It uses
  `App/ParentalControl`, so this app must not.
- [OnionUI/Onion#1923](https://github.com/OnionUI/Onion/pull/1923): daily limit in Tweaks, open in December 2026.
