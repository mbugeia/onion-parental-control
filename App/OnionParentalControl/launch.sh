#!/bin/sh
# "Parental control" in the Apps tab. Each start also (re)installs the startup script and
# makes sure the monitor is running, so copying the folder is the whole installation.
. /mnt/SDCARD/App/OnionParentalControl/env.sh
cd "$APPDIR" || exit 0
STARTUP=/mnt/SDCARD/.tmp_update/startup
mkdir -p "$STARTUP"
cmp -s startup.sh "$STARTUP/onion-parental-control.sh" || cp startup.sh "$STARTUP/onion-parental-control.sh"
sh ./monitor.sh > /dev/null 2>&1 &
"$PYTHON2" -m parental.ui --mode settings >> "$LOG" 2>&1
exit 0
