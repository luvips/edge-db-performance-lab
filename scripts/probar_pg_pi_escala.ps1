# Factibilidad ESCALADA de PostgreSQL JSONB en la Pi (1000 -> 5000 -> 10000 -> 25000 -> 50000), con monitor en la Pi.
# Se detiene en el primer nivel que falle. Contrasena de edgelab: 3 veces (copiar scripts, tunel, evidencia).
# Requiere haber ejecutado antes instalar_pg_pi.ps1 (usa artifacts\pg\dsn.txt). Salida: results/raw/postgres/PG_escala_salida.txt
param([int[]]$Sizes = @(1000, 5000, 10000, 25000, 50000))
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$localPort = 5433
$out = Join-Path $repo "results\raw\postgres\PG_escala_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host ($t -replace 'postgresql://[^@\s]*@', 'postgresql://***@') }
New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null
"" | Out-File -FilePath $out -Encoding utf8
$dsnFile = Join-Path $repo "artifacts\pg\dsn.txt"
if (-not (Test-Path $dsnFile)) { Write-Host "Falta artifacts\pg\dsn.txt: ejecuta primero instalar_pg_pi.ps1"; exit 1 }

Log "== $(Get-Date -Format o) PASO 1: copiar scripts de monitor a la Pi =="
scp scripts\pi_monitor_feas.sh scripts\pi_collect_feas.sh scripts\pi_start_pg.sh "${pi}:" 2>&1 | ForEach-Object { Log "$_" }

Log "== $(Get-Date -Format o) PASO 2: tunel y monitor =="
Write-Host "Se abrira una ventana con SSH (tunel). Teclea ahi la contrasena. NO la cierres hasta que termine."
$p = Start-Process -FilePath "ssh" -ArgumentList @("-L", "${localPort}:127.0.0.1:5432", $pi, "`"bash ~/pi_start_pg.sh; sleep 7200`"") -PassThru
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    if ($p.HasExited) { break }
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $ok = $true; break }
}
if (-not $ok) { Log "El tunel no se abrio. No se ejecuto nada."; exit 1 }
Start-Sleep -Seconds 8
$env:EDGEBENCH_PG_DSN = (Get-Content $dsnFile -Raw).Trim()

$fallo = $false
foreach ($n in $Sizes) {
    Log "== $(Get-Date -Format o) NIVEL ${n}: inicio =="
    $sw = [Diagnostics.Stopwatch]::StartNew()
    python -m edgebench feasibility --engine postgres --size $n --confirm-reset --expect-version 17 2>&1 | ForEach-Object { Log "$_" }
    $code = $LASTEXITCODE
    $sw.Stop()
    Log "== NIVEL ${n}: exit=$code, duracion total (carga + ANALYZE + Q1 + Q2 + validacion) = $([math]::Round($sw.Elapsed.TotalSeconds,1)) s =="
    if ($code -ne 0) { $fallo = $true; Log "Nivel $n NO paso. Se detiene la escalada (no se sustituye ni se omite)."; break }
}
try { Stop-Process -Id $p.Id -Force } catch {}

Log "== $(Get-Date -Format o) PASO 3: evidencia de estabilidad en la Pi =="
ssh $pi 'bash ~/pi_collect_feas.sh ~/trials/PG' 2>&1 | ForEach-Object { Log "$_" }
Log "== FIN (fallo=$fallo). Salida guardada en $out =="
