#!/bin/bash
# Runs inside the container. $1: setup, menu, switcher or game.
SD=/mnt/SDCARD; APP=$SD/App/OnionParentalControl; DATA=$SD/Saves/OnionParentalControl
sysdir=$SD/.tmp_update; miyoodir=/fake-miyoo
mkdir -p $SD/App $SD/RetroArch/.retroarch $sysdir/{config,logs} $miyoodir/app /customer/app
cp -R /app $APP; cp -R /onion/bin /onion/lib $sysdir/; cp /bench/python2.sh /python2.sh; chmod +x /python2.sh
echo '{"language": "fr.lang"}' > $SD/system.json
echo 'network_cmd_enable = "false"' > $SD/RetroArch/.retroarch/retroarch.cfg
sed -i 's#^PYTHON2=.*#PYTHON2=/python2.sh#' $APP/env.sh
sed -i 's/^INTERVAL = 30/INTERVAL = 3/' $APP/parental/monitor.py
event() { echo "$(date +%T) $*" >> /events; }; export -f event
check() { if grep -qE "$2" /events; then echo "ok    $1"; else echo "FAIL  $1"; failed=1; fi; }

if [ "$1" = setup ]; then  # first start of the app: choose a code, note the recovery code, set a limit
  export BENCH_BUTTONS="A B X Y L R START A B X Y L R START START DOWN DOWN DOWN A DOWN DOWN DOWN DOWN DOWN DOWN A"
  sh $APP/launch.sh; sleep 2; cat /events
  check "setup in French" "Nouveau code"; check "recovery code shown" "Code de secours / 1\."
  cp $DATA/settings.json /events; check "limit enabled" '"enabled": true'; check "recovery code saved" '"recovery_code": \{'
  cp $APP/config.json /events; check "app entry translated" "Contr.*parental"
  cp $SD/RetroArch/.retroarch/retroarch.cfg /events; check "network commands enabled" 'enable = "true"'
  cat /proc/[0-9]*/cmdline 2>/dev/null | tr '\0' ' ' > /events; check "monitor started" "parental\.monitor"
  cmp $APP/startup.sh $sysdir/startup/onion-parental-control.sh && echo "ok    startup script installed" || failed=1
  grep -A22 Traceback $sysdir/logs/*.log && failed=1
  exit ${failed:-0}
fi

/python2.sh /bench/prepare.py "$1"
# A killall that also finds programs run by qemu or under another name.
cat > /usr/bin/killall <<'K'
#!/bin/bash
for d in /proc/[0-9]*; do
  a=$(tr '\0' ' ' < $d/cmdline 2>/dev/null); case "$a" in "./$2 "*|"$2 "*) kill $1 ${d#/proc/};; esac
done
K
chmod +x /usr/bin/killall
# Onion's real functions, without its main loop nor what needs the hardware.
head -n -5 /onion/runtime.sh > /runtime.sh; . /runtime.sh 2> /dev/null
sysdir=$SD/.tmp_update; miyoodir=/fake-miyoo
for f in log mainUiBatPerc check_hide_recents mount_main_ui start_audioserver mute_theme_bgm save_settings \
  check_networking force_retroarch_cfg check_off_order bootScreen playActivity infoPanel sync runifnecessary; do
  eval "$f() { :; }"
done
printf '#!/bin/sh\necho 1\n' > /customer/app/jsonval; chmod +x /customer/app/jsonval
{ echo '#!/bin/bash'; echo 'event "MENU opened"'
  if [ "$1" = game ]; then  # a player who starts the game again 4 s after each return to the menu
    echo '(exec -a ./MainUI sleep 4) && echo "/python2.sh /bench/fakes/retroarch.py" > /tmp/cmd_to_run.sh && chmod +x /tmp/cmd_to_run.sh'
  else echo 'exec -a ./MainUI sleep 300'; fi; } > $miyoodir/app/MainUI
chmod +x $miyoodir/app/MainUI
{ echo '#!/bin/bash'; echo 'echo "$(date +%T)   PANEL $* (PYTHONHOME=$PYTHONHOME)" >> /events; sleep 1'; } > $sysdir/bin/infoPanel
chmod +x $sysdir/bin/infoPanel
if [ "$1" = switcher ]; then
  touch $sysdir/.runGameSwitcher; echo 'event "PREVIOUS GAME resumed"' > $sysdir/cmd_to_run.sh
  gameSwitcher() { event "SWITCHER opened"; bash -c 'exec -a gameSwitcher sleep 300'; }
fi
# On the lock screen, the parents wait 5 s, enter the code and add 30 min.
export BENCH_WAIT=5 BENCH_BUTTONS="A A B X Y L R START A"
sh $APP/startup.sh
( [ "$1" = switcher ] && check_switcher; while true; do check_main_ui; check_game; check_switcher; done ) > /runtime.log 2>&1 &
sleep 35; cat /events; echo "--- log"; grep -v "^ERROR" $sysdir/logs/onion-parental-control.log | tail -12
check "lock screen" "screen: (Bonne nuit|C'est fini)"; check "extra time choice" 'screen: Que faire'
last=$(tail -1 /events); case "$last" in *screen:*) echo "FAIL  back to the menu"; failed=1;; *) echo "ok    back to the menu";; esac
[ "$1" = switcher ] && grep -q "PREVIOUS GAME" /events && { echo "FAIL  the game resumed despite the lock"; failed=1; }
if [ "$1" = game ]; then
  check "warning" "PANEL --title Temps de jeu --message Plus que 1 minute.nde jeu"
  [ "$(grep -c PANEL /events)" = 1 ] && echo "ok    warned only once" || { echo "FAIL  warned only once"; failed=1; }
  check "game resumed" "receives UNPAUSE"; check "game closed" "receives QUIT"
  [ "$(sed -n '1,/screen:/p' /events | grep -c 'GAME started')" = 1 ] && echo "ok    locked before a restart" || failed=1
fi
grep -A9 Traceback $sysdir/logs/*.log && failed=1
exit ${failed:-0}
