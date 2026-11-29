#!/bin/bash
# Inventario de la Pi para G0 (solo lectura, sin root). Corre EN la Pi: bash pi_inventory.sh
export PAGER=cat SYSTEMD_PAGER=cat SYSTEMD_COLORS=0
sec() { echo; echo "##### $1"; }
sec "fecha_y_arranque"; date -u +%FT%TZ; echo "uptime_desde=$(uptime -s)"; echo "boot_id=$(cat /proc/sys/kernel/random/boot_id)"
sec "os_kernel"; uname -a; cat /etc/os-release | head -4; cat /etc/rpi-issue 2>&1 | head -3; vcgencmd version 2>&1 | head -3
sec "cpu"; lscpu 2>&1 | grep -E 'Architecture|Model name|CPU\(s\)|Thread|max MHz|min MHz'; grep -m1 Features /proc/cpuinfo
sec "memoria"; free -m; swapon --show 2>&1; zramctl 2>&1
sec "almacenamiento"; lsblk -o NAME,SIZE,TYPE,MOUNTPOINT 2>&1; df -h / /boot/firmware 2>&1
sec "termico_y_reloj"; vcgencmd measure_temp; vcgencmd get_throttled; vcgencmd measure_clock arm; vcgencmd measure_volts core 2>&1
sec "red"; ip -br a 2>&1; (iw dev wlan0 link 2>&1 | head -8); (iw dev wlan0 get power_save 2>&1 | head -2)
sec "reloj_ntp"; timedatectl 2>&1
sec "arranque"; cat /proc/cmdline; grep -v -E '^\s*(#|$)' /boot/firmware/config.txt 2>&1
sec "servicios_en_ejecucion"; systemctl list-units --type=service --state=running --no-pager --no-legend | awk '{print $1}'
sec "temporizadores"; systemctl list-timers --all --no-pager --no-legend | awk '{print $(NF-1), $NF}'
sec "puertos_escucha"; ss -ltn 2>&1
sec "procesos_por_memoria"; ps -eo pid,comm,%cpu,%mem,rss --sort=-rss | head -12
sec "motores_instalados_o_corriendo"; (dpkg -l 2>/dev/null | grep -i -E 'mongo|postgres|libpq' || echo sin_paquetes_de_motores); (pgrep -a -i 'mongo|postgres' || echo sin_procesos_de_motores); (getent passwd postgres || echo sin_usuario_postgres)
sec "fin"; date -u +%FT%TZ
