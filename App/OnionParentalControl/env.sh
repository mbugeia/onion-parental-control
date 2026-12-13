#!/bin/sh
# Environment for the Python 2.7 shipped with Onion (after Emu/PORTS/launch_python2.sh).
# shellcheck disable=SC2034  # PYTHON2 is used by the scripts that source this file
APPDIR=/mnt/SDCARD/App/OnionParentalControl
PARASYTE=/mnt/SDCARD/.tmp_update/lib/parasyte
PYTHON2=/mnt/SDCARD/.tmp_update/bin/parasyte/python2
LOG=/mnt/SDCARD/.tmp_update/logs/onion-parental-control.log
# Original path, needed to run Onion's own programs from Python.
export ONION_LD_LIBRARY_PATH="${ONION_LD_LIBRARY_PATH:-$LD_LIBRARY_PATH}"
export PYTHONHOME="$PARASYTE/python2.7:$PARASYTE/python2.7/site-packages:$PARASYTE/python2.7/lib-dynload"
export PYTHONPATH="$APPDIR:$PARASYTE/python2.7:$PARASYTE/python2.7/site-packages:$PARASYTE/python2.7/lib-dynload"
export LD_LIBRARY_PATH="$PARASYTE:$PARASYTE/python2.7/:$PARASYTE/python2.7/lib-dynload:$ONION_LD_LIBRARY_PATH"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$(dirname "$LOG")"
