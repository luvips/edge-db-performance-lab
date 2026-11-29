#!/bin/bash
# Monitor de la Pi durante pruebas de factibilidad escaladas (cada 5 s). Corre EN la Pi.
# Uso: bash pi_monitor_feas.sh [proceso=mongod] [directorio=~/trials/B-armv8a-7.3.4]
# Escribe feas_monitor.csv y feas_monitor.pid en el directorio.
# PARADA DE SEGURIDAD: si cualquier bit ACTUAL de get_throttled (0xF: bajo voltaje, frecuencia limitada, throttling,
# limite termico suave) esta activo, intenta detener el motor y lo anota como STOP_THROTTLE.
#   - mongod: pkill -x mongod (mismo usuario).
#   - postgres: sus procesos son del usuario postgres; solo se detiene si existe sudo sin contrasena para ello
#     (sudo -n systemctl stop postgresql). Si no, queda anotado y la persona debe intervenir.
# No define umbral de grados: max_temp_c es decision de la persona; aqui solo se registra la temperatura.
PROC=${1:-mongod}
D=${2:-$HOME/trials/B-armv8a-7.3.4}
mkdir -p "$D"
OUT=$D/feas_monitor.csv
echo $$ > "$D/feas_monitor.pid"
echo "utc,temp_c,throttled,mem_available_kb,motor_vivo" > "$OUT"
while true; do
  t=$(vcgencmd measure_temp | sed 's/[^0-9.]//g')
  th=$(vcgencmd get_throttled | cut -d= -f2)
  m=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
  if pgrep -x "$PROC" >/dev/null; then a=1; else a=0; fi
  echo "$(date -u +%FT%TZ),$t,$th,$m,$a" >> "$OUT"
  if [ $(( th & 0xF )) -ne 0 ]; then
    if [ "$PROC" = "mongod" ]; then pkill -x mongod; else sudo -n systemctl stop postgresql 2>/dev/null; fi
    echo "STOP_THROTTLE $th" >> "$OUT"
  fi
  sleep 5
done
