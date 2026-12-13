#!/bin/sh
# Lock screen, started by Onion in place of the menu (see parental/system.py).
. /mnt/SDCARD/App/OnionParentalControl/env.sh
cd "$APPDIR" || exit 0
"$PYTHON2" -m parental.ui --mode lock >> "$LOG" 2>&1
echo "$(date '+%Y-%m-%d %H:%M:%S') lock screen closed, status $?" >> "$LOG"
exit 0
