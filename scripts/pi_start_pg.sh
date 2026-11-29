#!/bin/bash
# Arranca el monitor de la Pi para PostgreSQL (el cluster lo gestiona systemd). Corre EN la Pi.
D=$HOME/trials/PG
mkdir -p "$D"
[ -f "$D/feas_monitor.pid" ] && kill "$(cat "$D/feas_monitor.pid")" 2>/dev/null
nohup bash "$HOME/pi_monitor_feas.sh" postgres "$D" >/dev/null 2>&1 &
sleep 3
echo "ESTADO_PI: $(pg_lsclusters 2>&1 | tail -n +2) monitor_pid=$(cat "$D/feas_monitor.pid" 2>/dev/null) $(vcgencmd measure_temp)"
