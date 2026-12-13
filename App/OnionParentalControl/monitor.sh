#!/bin/sh
# Play time monitor, running in the background.
. /mnt/SDCARD/App/OnionParentalControl/env.sh
cd "$APPDIR" || exit 1
exec "$PYTHON2" -m parental.monitor >> "$LOG" 2>&1
