#!/bin/sh
# The console's Python 2.7, run through qemu, with the fake pygame first in the path.
P=/mnt/SDCARD/.tmp_update/lib/parasyte
H="$P/python2.7:$P/python2.7/site-packages:$P/python2.7/lib-dynload"
L="$P:$P/python2.7/:$P/python2.7/lib-dynload"
exec qemu-arm-static -E LD_LIBRARY_PATH="$L" -E PYTHONHOME="$H" \
  -E PYTHONPATH="/bench/fakes:/mnt/SDCARD/App/OnionParentalControl:$H" -E PYTHONDONTWRITEBYTECODE=1 \
  $P/ld-linux-armhf.so.3 --library-path "$L" /mnt/SDCARD/.tmp_update/bin/parasyte/python2 "$@"
