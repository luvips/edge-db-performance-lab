# Persistencia de PostgreSQL: reinicia el cluster (cierre limpio por systemd), verifica que sigan N documentos y recoge evidencia.
# Uso: -Size N (documentos que DEBEN seguir cargados). Contrasena de edgelab: 3 veces (reinicio, tunel, evidencia).
# Salida: results/raw/postgres/PG_reinicio_N_salida.txt
param([int]$Size = 50000)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$localPort = 5433
$out = Join-Path $repo "results\raw\postgres\PG_reinicio_${Size}_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host ($t -replace 'postgresql://[^@\s]*@', 'postgresql://***@') }
"" | Out-File -FilePath $out -Encoding utf8
$dsnFile = Join-Path $repo "artifacts\pg\dsn.txt"
$estado = 'export PAGER=cat SYSTEMD_PAGER=cat; echo BOOT_ID=$(cat /proc/sys/kernel/random/boot_id); echo UPTIME_DESDE=$(uptime -s); vcgencmd measure_temp; vcgencmd get_throttled; free -m | sed -n 2p; pg_lsclusters'

Log "== $(Get-Date -Format o) PASO 1: estado ANTES y reinicio del cluster =="
$r1 = $estado + '; echo REINICIANDO; sudo systemctl restart postgresql@$(ls /etc/postgresql | sort -n | tail -1)-main; sleep 6; echo TRAS_REINICIAR:; ' + $estado
ssh -t -q $pi $r1 2>&1 | ForEach-Object { Log "$_" }

Log "== $(Get-Date -Format o) PASO 2: tunel y feasibility --after-restart =="
Write-Host "Se abrira una ventana con SSH (tunel). Teclea ahi la contrasena. NO la cierres hasta que termine."
$p = Start-Process -FilePath "ssh" -ArgumentList @("-L", "${localPort}:127.0.0.1:5432", $pi, "sleep 600") -PassThru
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    if ($p.HasExited) { break }
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $ok = $true; break }
}
if (-not $ok) { Log "El tunel no se abrio. No se ejecuto la verificacion."; exit 1 }
Start-Sleep -Seconds 3
$env:EDGEBENCH_PG_DSN = (Get-Content $dsnFile -Raw).Trim()
python -m edgebench feasibility --engine postgres --size $Size --after-restart --expect-version 17 2>&1 | ForEach-Object { Log "$_" }
try { Stop-Process -Id $p.Id -Force } catch {}

Log "== $(Get-Date -Format o) PASO 3: evidencia DESPUES =="
ssh $pi ($estado + '; echo OOM_O_KILLS:; (dmesg 2>&1 | grep -i -E ''out of memory|oom-kill|killed process'' | tail -5); echo FIN_OOM') 2>&1 | ForEach-Object { Log "$_" }
Log "== FIN. Salida guardada en $out =="
