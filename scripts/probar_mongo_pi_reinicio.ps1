# F-MDB-001, fase 2: reinicio limpio de mongod, verificacion de persistencia y evidencia de estabilidad de la Pi.
# Pide la contrasena de edgelab 3 veces (reinicio, tunel, evidencia final). No guarda contrasenas.
# Uso: -Size N (documentos que DEBEN seguir cargados en el motor). Salida: results/raw/mongo_candidates/B_reinicio_N_salida.txt (UTF-8)
param([int]$Size = 1000)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$localPort = 27018
$out = Join-Path $repo "results\raw\mongo_candidates\B_reinicio_${Size}_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
"" | Out-File -FilePath $out -Encoding utf8

$dir = '~/trials/B-armv8a-7.3.4'
$estado = 'echo BOOT_ID=$(cat /proc/sys/kernel/random/boot_id); echo UPTIME_DESDE=$(uptime -s); vcgencmd measure_temp; vcgencmd get_throttled; free -m | sed -n 2p; (pgrep -a mongod || echo sin_mongod_antes)'
$cierre = 'echo OOM_O_KILLS:; (dmesg 2>&1 | grep -i -E ''out of memory|oom-kill|killed process'' | tail -5); echo FIN_OOM; echo LOG_MONGOD_ULTIMAS:; tail -n 15 ~/trials/B-armv8a-7.3.4/mongod.log | cut -c1-240'

Log "== $(Get-Date -Format o) PASO 1: estado ANTES del reinicio y reinicio limpio de mongod =="
$r1 = "cd $dir && $estado && echo APAGANDO && x/mongodb/bin/mongod --dbpath `$PWD/data --shutdown; sleep 3; echo TRAS_APAGAR:; pgrep -a mongod || echo sin_mongod; x/mongodb/bin/mongod --dbpath `$PWD/data --bind_ip 127.0.0.1 --port 27017 --wiredTigerCacheSizeGB 0.25 --logpath `$PWD/mongod.log --logappend --fork >/dev/null; sleep 6; echo TRAS_ARRANCAR:; $estado"
ssh $pi $r1 2>&1 | ForEach-Object { Log $_ }

Log "== $(Get-Date -Format o) PASO 2: tunel y feasibility --after-restart =="
Write-Host "Se abrira una ventana con SSH (tunel). Teclea la contrasena ahi. NO la cierres hasta que termine la prueba."
$p = Start-Process -FilePath "ssh" -ArgumentList @("-L", "${localPort}:127.0.0.1:27017", $pi, "sleep 600") -PassThru
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    if ($p.HasExited) { break }
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $ok = $true; break }
}
if (-not $ok) { Log "El tunel no se abrio. No se ejecuto la verificacion."; exit 1 }
Start-Sleep -Seconds 3
$env:EDGEBENCH_MONGO_URI = "mongodb://127.0.0.1:$localPort"
python -m edgebench feasibility --engine mongo --size $Size --after-restart --expect-version 7.3.4 2>&1 | ForEach-Object { Log $_ }
try { Stop-Process -Id $p.Id -Force } catch {}

Log "== $(Get-Date -Format o) PASO 3: evidencia de estabilidad DESPUES de la prueba =="
ssh $pi "$estado; $cierre" 2>&1 | ForEach-Object { Log $_ }
Log "== FIN. Salida guardada en $out =="
