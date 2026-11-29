#!/bin/bash
# Arranca mongod 7.3.4 (si no corre) y el monitor de la Pi. Corre EN la Pi. Sin pkill -f (se auto-mataba).
D=~/trials/B-armv8a-7.3.4
cd "$D" || exit 1
if ! pgrep -x mongod >/dev/null; then
  mkdir -p data
  x/mongodb/bin/mongod --dbpath "$D/data" --bind_ip 127.0.0.1 --port 27017 --wiredTigerCacheSizeGB 0.25 --logpath "$D/mongod.log" --logappend --fork >/dev/null
fi
[ -f "$D/feas_monitor.pid" ] && kill "$(cat "$D/feas_monitor.pid")" 2>/dev/null
nohup bash "$D/pi_monitor_feas.sh" >/dev/null 2>&1 &
sleep 3
echo "ESTADO_PI: mongod=$(pgrep -x mongod | head -1) monitor_pid=$(cat "$D/feas_monitor.pid" 2>/dev/null) $(vcgencmd measure_temp)"
