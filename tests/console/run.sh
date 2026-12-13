#!/bin/bash
# End-to-end replay with the console's real Python (ARM, through qemu) and Onion's real
# runtime.sh; the menu, the game and pygame are fakes. It does NOT test the real display.
#
# Usage: tests/console/run.sh path/to/onion.pak [setup|menu|switcher|game ...]
# onion.pak is in miyoo/app/.tmp_update/ of an Onion release. Needs Docker and 7z.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
PAK=${1:?path to onion.pak}; shift
[ $# -gt 0 ] || set -- setup menu switcher game
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
7z x -y -o"$TMP" "$PAK" .tmp_update/bin/parasyte .tmp_update/lib/parasyte .tmp_update/runtime.sh > /dev/null
chmod +x "$TMP"/.tmp_update/bin/parasyte/* "$TMP"/.tmp_update/lib/parasyte/ld-linux-armhf.so.3
docker build -q -t onion-parental-control-bench - < "$HERE/Dockerfile" > /dev/null
status=0
for scenario in "$@"; do
  echo "=== $scenario"
  docker run --rm --network none -v "$TMP/.tmp_update":/onion:ro -v "$ROOT/App/OnionParentalControl":/app:ro \
    -v "$HERE":/bench:ro onion-parental-control-bench bash /bench/scenario.sh "$scenario" || status=1
done
exit $status
