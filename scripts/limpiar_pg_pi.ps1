# Cierra la etapa PostgreSQL: detiene el cluster, copia log y monitor al PC (hash verificado) y, SOLO si coinciden,
# hace apt purge de los paquetes que instalo este proyecto, borra sus directorios y verifica que no queda nada.
# Contrasena de edgelab: 3 veces (parar+empaquetar, copiar, purgar). sudo puede pedirla tambien.
# Salida: results/raw/postgres/PG_limpieza_salida.txt (UTF-8)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$ev = Join-Path $repo "results\raw\postgres"
$tmp = Join-Path $repo "artifacts\pg\evidencia"
$out = Join-Path $ev "PG_limpieza_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
New-Item -ItemType Directory -Force -Path $ev, $tmp | Out-Null
"" | Out-File -FilePath $out -Encoding utf8

Log "== $(Get-Date -Format o) PASO 1: detener el cluster y empaquetar log + monitor =="
$r1 = 'export PAGER=cat; sudo systemctl stop postgresql; sleep 2; (pgrep -x postgres || echo sin_postgres_tras_detener); sudo cp /var/log/postgresql/postgresql-17-main.log ~/pg_main.log && sudo chown edgelab:edgelab ~/pg_main.log && cp ~/trials/PG/feas_monitor.csv ~/pg_feas_monitor.csv && tar czf ~/evidencia_PG.tgz -C ~ pg_main.log pg_feas_monitor.csv && sha256sum ~/evidencia_PG.tgz'
$res1 = ssh -t -q $pi $r1 2>&1 | ForEach-Object { ("$_" -replace "`r", "") }
$res1 | ForEach-Object { Log $_ }
$rx = '([0-9a-f]{64})\s+\S*evidencia_PG\.tgz'
$line = ($res1 | Where-Object { $_ -match $rx } | Select-Object -Last 1)
if (-not $line) { Log "No se obtuvo el hash del paquete remoto. NO se purga nada."; exit 1 }
[void]($line -match $rx); $remoteHash = $Matches[1]

Log "== $(Get-Date -Format o) PASO 2: copiar al PC y verificar =="
$bundle = Join-Path $tmp "evidencia_PG.tgz"
scp "${pi}:evidencia_PG.tgz" $bundle 2>&1 | ForEach-Object { Log "$_" }
$localHash = (Get-FileHash -Algorithm SHA256 $bundle).Hash.ToLower()
Log "hash paquete remoto=$remoteHash local=$localHash"
if ($localHash -ne $remoteHash) { Log "El paquete NO coincide. NO se purga nada."; exit 1 }
tar -xzf $bundle -C $tmp
Copy-Item (Join-Path $tmp "pg_main.log") (Join-Path $ev "PG_main.log") -Force
Copy-Item (Join-Path $tmp "pg_feas_monitor.csv") (Join-Path $ev "PG_feas_monitor.csv") -Force
Log "Evidencia copiada: PG_main.log, PG_feas_monitor.csv"

Log "== $(Get-Date -Format o) PASO 3: purgar PostgreSQL y verificar =="
$pkgs = "libpq5 postgresql postgresql-17 postgresql-client-17 postgresql-client-common postgresql-common postgresql-common-dev"
$r3 = 'export PAGER=cat DEBIAN_FRONTEND=noninteractive; sudo systemctl disable postgresql 2>&1 | tail -1; sudo apt-get purge -y ' + $pkgs + ' > /tmp/purge_pg.log 2>&1 && sudo rm -rf /var/lib/postgresql /etc/postgresql /var/log/postgresql; echo PURGA_APT_ULTIMAS:; tail -n 4 /tmp/purge_pg.log; rm -rf ~/trials/PG ~/evidencia_PG.tgz ~/pg_main.log ~/pg_feas_monitor.csv ~/pi_pg_install.sh ~/pi_monitor_feas.sh ~/pi_collect_feas.sh ~/pi_start_pg.sh /tmp/purge_pg.log; rmdir ~/trials 2>/dev/null; echo VERIFICACION:; (pgrep -a postgres || echo sin_procesos_postgres); (ss -ltn | grep -E '':5432\b'' || echo puerto_5432_libre); (systemctl list-units --all 2>/dev/null | grep -i postgres || echo sin_unidades_postgres); (dpkg -l 2>/dev/null | grep -E ''^ii\s+(postgresql|libpq)'' || echo sin_paquetes_postgres_ni_libpq); (ls -d /etc/postgresql /var/lib/postgresql /var/log/postgresql ~/trials 2>&1 | sed ''s/^/RESTO: /''); (id postgres 2>&1 | head -1); echo AUTOREMOVE_SIMULADO:; (apt-get -s autoremove 2>/dev/null | grep ''^Remv'' | head -15 || true); df -h / | tail -1; free -m | sed -n 2p'
ssh -t -q $pi $r3 2>&1 | ForEach-Object { Log ("$_" -replace "`r", "") }
Log "== FIN. Salida guardada en $out =="
