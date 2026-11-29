#!/bin/bash
# Recoge evidencia de estabilidad en la Pi tras una prueba escalada y detiene el monitor.
# Uso: bash pi_collect_feas.sh [directorio=~/trials/B-armv8a-7.3.4]
D=${1:-$HOME/trials/B-armv8a-7.3.4}
[ -f "$D/feas_monitor.pid" ] && kill "$(cat "$D/feas_monitor.pid")" 2>/dev/null; rm -f "$D/feas_monitor.pid"
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
echo "UPTIME_DESDE=$(uptime -s)"
echo "AHORA: $(vcgencmd measure_temp) $(vcgencmd get_throttled)"
echo MONITOR_RESUMEN:
awk -F, 'NR>1 && $2!="" {n++; if($2+0>mx)mx=$2+0; if(mn==""||$4+0<mn)mn=$4+0; if($3!="0x0")fl=fl" "$3; if($5=="0")dead++} END{print "muestras="n" temp_max_c="mx" mem_available_min_kb="mn" muestras_sin_motor="dead+0" throttled_distintos_de_0x0=["fl"]"}' "$D/feas_monitor.csv"
grep STOP_THROTTLE "$D/feas_monitor.csv" || echo "sin parada por throttling"
echo OOM_O_KILLS:
dmesg 2>&1 | grep -i -E 'out of memory|oom-kill|killed process' | tail -5
echo FIN_OOM
if [ -f "$D/mongod.log" ]; then
  echo TAMANO_DATOS: $(du -sh "$D/data" 2>/dev/null | cut -f1)
  echo LOG_MONGOD_ULTIMAS:; tail -n 15 "$D/mongod.log" | cut -c1-240
else
  echo "CLUSTERS:"; pg_lsclusters 2>&1
  echo LOG_POSTGRES_ULTIMAS:; tail -n 15 /var/log/postgresql/postgresql-*-main.log 2>&1 | cut -c1-240
fi
