#!/usr/bin/env bash
# Telemetría de la Pi a ~1 Hz por stdout (la recoge el PC; nada se guarda en la microSD). Solo lectura.
# Uso: ssh usuario@pi "bash -s -- <segundos> <nombre_proceso_motor>" < telemetry.sh   (mongod | postgres)
# Limitaciones: ~8 procesos por muestra => overhead NO medido; RSS suma páginas compartidas (PostgreSQL
# las cuenta por proceso); un bit 'throttled' histórico no prueba que ocurrió en la corrida.
DURATION=${1:-600}; PROC=${2:-}
echo "# start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) boot_id=$(cat /proc/sys/kernel/random/boot_id) kernel=$(uname -r) os=$(. /etc/os-release; echo "$PRETTY_NAME" | tr ' ' '_') proc=$PROC duration_s=$DURATION"
echo "seq,utc,uptime_s,temp_c,arm_clock_hz,throttled,mem_available_kb,cpu_user,cpu_nice,cpu_system,cpu_idle,cpu_iowait,cpu_irq,cpu_softirq,cpu_steal,io_read_sectors,io_write_sectors,engine_rss_kb"
for ((i=0; i<DURATION; i++)); do
  utc=$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)
  up=$(cut -d' ' -f1 /proc/uptime)
  t=$(vcgencmd measure_temp 2>/dev/null | sed 's/[^0-9.]//g')
  f=$(vcgencmd measure_clock arm 2>/dev/null | cut -d= -f2)
  th=$(vcgencmd get_throttled 2>/dev/null | cut -d= -f2)
  ma=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
  cpu=$(awk '/^cpu /{print $2","$3","$4","$5","$6","$7","$8","$9}' /proc/stat)
  io=$(awk '$3=="mmcblk0"{print $6","$10}' /proc/diskstats)
  rss=""
  if [ -n "$PROC" ]; then rss=0; for p in $(pgrep -x "$PROC"); do v=$(awk '/VmRSS/{print $2}' /proc/$p/status 2>/dev/null); rss=$((rss + ${v:-0})); done; fi
  echo "$i,$utc,$up,$t,$f,$th,$ma,$cpu,$io,$rss"
  sleep 1
done
echo "# end_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) boot_id=$(cat /proc/sys/kernel/random/boot_id)"
