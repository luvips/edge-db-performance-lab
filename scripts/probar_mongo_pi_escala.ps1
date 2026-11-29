# F-MDB-001, fase 3: factibilidad ESCALADA (1000 -> 5000 -> 10000 -> 25000 -> 50000) con monitor en la Pi.
# Se detiene en el primer nivel que falle. Contrasena de edgelab: 3 veces (copiar scripts, tunel, evidencia).
# Salida: results/raw/mongo_candidates/B_escala_salida.txt (UTF-8)
param([int[]]$Sizes = @(5000, 10000, 25000, 50000))
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$localPort = 27018
$dir = "trials/B-armv8a-7.3.4"
$out = Join-Path $repo "results\raw\mongo_candidates\B_escala_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
"" | Out-File -FilePath $out -Encoding utf8

Log "== $(Get-Date -Format o) PASO 1: copiar scripts de monitor a la Pi =="
scp scripts\pi_monitor_feas.sh scripts\pi_collect_feas.sh scripts\pi_start_feas.sh "${pi}:${dir}/" 2>&1 | ForEach-Object { Log $_ }

Log "== $(Get-Date -Format o) PASO 2: tunel, mongod y monitor =="
$remote = "bash ~/$dir/pi_start_feas.sh; sleep 7200"
Write-Host "Se abrira una ventana con SSH (tunel). Teclea ahi la contrasena. NO la cierres hasta que termine."
$p = Start-Process -FilePath "ssh" -ArgumentList @("-L", "${localPort}:127.0.0.1:27017", $pi, "`"$remote`"") -PassThru
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    if ($p.HasExited) { break }
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $ok = $true; break }
}
if (-not $ok) { Log "El tunel no se abrio. No se ejecuto nada."; exit 1 }
Start-Sleep -Seconds 10
$env:EDGEBENCH_MONGO_URI = "mongodb://127.0.0.1:$localPort"

$fallo = $false
foreach ($n in $Sizes) {
    Log "== $(Get-Date -Format o) NIVEL ${n}: inicio =="
    $sw = [Diagnostics.Stopwatch]::StartNew()
    python -m edgebench feasibility --engine mongo --size $n --confirm-reset --expect-version 7.3.4 2>&1 | ForEach-Object { Log $_ }
    $code = $LASTEXITCODE
    $sw.Stop()
    Log "== NIVEL ${n}: exit=$code, duracion total (carga + Q1 + Q2 + validacion) = $([math]::Round($sw.Elapsed.TotalSeconds,1)) s =="
    if ($code -ne 0) { $fallo = $true; Log "Nivel $n NO paso. Se detiene la escalada (no se sustituye ni se omite)."; break }
}
try { Stop-Process -Id $p.Id -Force } catch {}

Log "== $(Get-Date -Format o) PASO 3: evidencia de estabilidad en la Pi =="
ssh $pi "bash ~/$dir/pi_collect_feas.sh" 2>&1 | ForEach-Object { Log $_ }
Log "== FIN (fallo=$fallo). Salida guardada en $out =="
