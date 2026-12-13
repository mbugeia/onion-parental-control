#!/bin/sh
# Copied to .tmp_update/startup/ and run by Onion at every boot. Must return immediately.
# Does nothing once the app folder has been deleted.
[ -f /mnt/SDCARD/App/OnionParentalControl/monitor.sh ] || exit 0
sh /mnt/SDCARD/App/OnionParentalControl/monitor.sh > /dev/null 2>&1 &
exit 0
