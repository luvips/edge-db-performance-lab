#!/bin/bash
# Congelado de servicios para G0 / benchmark (reversible). Corre EN la Pi como root:
#   sudo bash pi_freeze.sh apply|undo|status
# Guarda el estado previo de las unidades para poder deshacerlo.
export PAGER=cat SYSTEMD_PAGER=cat SYSTEMD_COLORS=0
UNITS="apt-daily.timer apt-daily-upgrade.timer fstrim.timer man-db.timer e2scrub_all.timer dpkg-db-backup.timer bluetooth.service hciuart.service avahi-daemon.service avahi-daemon.socket"
STATE=/var/lib/edgedb_freeze_estado.txt
exists() { systemctl list-unit-files "$1" 2>/dev/null | grep -q "^$1"; }
status() {
  for u in $UNITS; do
    if exists "$u"; then echo "$u enabled=$(systemctl is-enabled "$u" 2>&1 | head -1) active=$(systemctl is-active "$u" 2>&1 | head -1)"; else echo "$u (no existe)"; fi
  done
}
resumen() {
  echo "SERVICIOS_EN_EJECUCION:"; systemctl list-units --type=service --state=running --no-pager --no-legend | awk '{print $1}'
  echo "TEMPORIZADORES:"; systemctl list-timers --all --no-pager --no-legend | awk '{print $(NF-1), $NF}'
  echo "UNIDADES_FALLIDAS: $(systemctl --failed --no-legend --no-pager | wc -l)"
}
case "$1" in
  apply)
    if [ -f "$STATE" ]; then echo "ESTADO_ANTES (ya guardado, no se sobrescribe):"; cat "$STATE"; else echo "ESTADO_ANTES:"; status | tee "$STATE"; fi
    for u in $UNITS; do exists "$u" && { echo "-- disable --now $u"; systemctl disable --now "$u" 2>&1 | tail -1; }; done
    if getent passwd postgres >/dev/null; then userdel postgres 2>&1; groupdel postgres 2>/dev/null; echo "usuario_postgres_borrado"; else echo "usuario_postgres_ya_inexistente"; fi
    echo "ESTADO_DESPUES:"; status
    resumen ;;
  undo)
    [ -f "$STATE" ] || { echo "no hay estado guardado"; exit 1; }
    grep "enabled=enabled" "$STATE" | awk '{print $1}' | while read -r u; do echo "-- enable --now $u"; systemctl enable --now "$u" 2>&1 | tail -1; done
    status ;;
  status) status; resumen ;;
  *) echo "uso: sudo bash pi_freeze.sh apply|undo|status"; exit 2 ;;
esac
