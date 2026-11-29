#!/bin/bash
# Instala PostgreSQL desde apt (Debian) y lo deja ACOTADO para la Pi. Corre EN la Pi como root:
#   sudo bash pi_pg_install.sh <password_del_rol_edgebench>
# Los valores de memoria son una SUGERENCIA inicial, no validada: se ajustan con el piloto y se registran como desviacion/decision.
PW="${1:?falta el password del rol}"
export DEBIAN_FRONTEND=noninteractive PAGER=cat SYSTEMD_PAGER=cat PSQL_PAGER=cat GIT_PAGER=cat
export SYSTEMD_COLORS=0
echo "ANTES:"; (dpkg -l | grep -E '^ii\s+(postgresql|libpq)' || echo sin_paquetes_postgres); free -m | sed -n 2p; df -h / | tail -1
apt-get update -q 2>&1 | tail -2
apt-get install -y -q --no-install-recommends postgresql 2>&1 | tail -6
echo "PAQUETES_INSTALADOS:"; dpkg -l | grep -E '^ii\s+(postgresql|libpq)' | awk '{print $2, $3}'
MAJ=$(ls /etc/postgresql 2>/dev/null | sort -n | tail -1)
[ -z "$MAJ" ] && { echo "ERROR: no se creo el cluster"; exit 1; }
CONF=/etc/postgresql/$MAJ/main/conf.d/edgebench.conf
cat > "$CONF" <<CFG
# EDGE-DB: valores iniciales acotados para Pi Zero 2 W (415 MiB de RAM). Sugerencia NO validada; no cambia durabilidad (fsync intacto).
listen_addresses = 'localhost'
shared_buffers = 64MB
work_mem = 4MB
maintenance_work_mem = 32MB
max_connections = 20
CFG
systemctl restart "postgresql@${MAJ}-main"
sleep 5
echo "CLUSTERS:"; pg_lsclusters
runuser -u postgres -- psql -P pager=off -v ON_ERROR_STOP=1 -c "CREATE ROLE edgebench LOGIN PASSWORD '$PW'" 2>&1 \
  || runuser -u postgres -- psql -P pager=off -c "ALTER ROLE edgebench PASSWORD '$PW'" 2>&1
runuser -u postgres -- psql -P pager=off -c "CREATE DATABASE edgebench OWNER edgebench" 2>&1
echo "AJUSTES_ACTIVOS:"
runuser -u postgres -- psql -P pager=off -At -c "SHOW server_version" -c "SHOW shared_buffers" -c "SHOW work_mem" -c "SHOW max_connections" -c "SHOW listen_addresses" 2>&1
echo "SERVICIO_AL_ARRANQUE: $(systemctl is-enabled postgresql 2>&1)"
free -m | sed -n 2p
echo "FIN_INSTALACION"
