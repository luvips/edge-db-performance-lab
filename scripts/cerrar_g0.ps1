# G0 final sobre la Pi LIMPIA (sin motores): congelado de servicios, inventario, RTT por Wi-Fi desde el laptop y baseline de reposo.
# ANTES de correr: DESCONECTA el cable USB de datos (solo alimentacion por PWR IN) y no uses la Pi durante el baseline.
# Contrasena de edgelab por SSH: 4 veces (copiar, congelar con sudo, inventario, baseline). Duracion ~20 min.
# Salidas en results/raw/g0/ (UTF-8): G0_salida.txt, G0_congelado.txt, G0_inventario.txt, G0_rtt_laptop_pi.csv, G0_reloj_laptop.txt, B-002_idle_baseline.csv
param([int]$BaselineSegundos = 600, [int]$PingN = 100, [int]$ReposoSegundos = 120, [switch]$IgnorarUSB, [switch]$SaltarCongelado)
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$g0 = Join-Path $repo "results\raw\g0"
$out = Join-Path $g0 "G0_salida.txt"
New-Item -ItemType Directory -Force -Path $g0 | Out-Null
"" | Out-File -FilePath $out -Encoding utf8
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
function Pct($sorted, $p) { $n = $sorted.Count; if ($n -eq 0) { return $null }; $k = ($n - 1) * $p / 100.0; $f = [math]::Floor($k); $c = [math]::Min($f + 1, $n - 1); return [math]::Round($sorted[$f] + ($sorted[$c] - $sorted[$f]) * ($k - $f), 3) }

Log "== $(Get-Date -Format o) PASO 0: comprobar que el cable USB de datos esta desconectado =="
$usb = Test-Connection -ComputerName 10.12.194.1 -Count 1 -Quiet -ErrorAction SilentlyContinue
if ($usb -and -not $IgnorarUSB) { Log "10.12.194.1 (USB gadget) RESPONDE: el cable de datos sigue conectado. Desconectalo y vuelve a ejecutar (o usa -IgnorarUSB y se registra)."; exit 1 }
Log "USB gadget responde: $usb (IgnorarUSB=$($IgnorarUSB.IsPresent))"

if ($SaltarCongelado) { Log "PASOS 1-2 omitidos (-SaltarCongelado): el congelado ya se aplico antes." } else {
Log "== $(Get-Date -Format o) PASO 1: copiar scripts a la Pi =="
scp scripts\pi_freeze.sh scripts\pi_inventory.sh scripts\telemetry.sh "${pi}:" 2>&1 | ForEach-Object { Log "$_" }

Log "== $(Get-Date -Format o) PASO 2: congelar servicios (sudo) =="
ssh -t -q $pi "sudo bash ~/pi_freeze.sh apply" 2>&1 | ForEach-Object { ("$_" -replace "`r", "") } | ForEach-Object { $_ | Out-File -FilePath (Join-Path $g0 "G0_congelado.txt") -Append -Encoding utf8; Log $_ }

}

Log "== $(Get-Date -Format o) PASO 3: inventario (tras el congelado) =="
ssh -q $pi "bash ~/pi_inventory.sh" 2>&1 | ForEach-Object { ("$_" -replace "`r", "") } | Out-File -FilePath (Join-Path $g0 "G0_inventario.txt") -Encoding utf8
Log "inventario guardado en G0_inventario.txt"

Log "== $(Get-Date -Format o) PASO 4: RTT laptop -> Pi por Wi-Fi ($PingN pings) y reloj del laptop =="
$r = Test-Connection -ComputerName 192.168.100.16 -Count $PingN -ErrorAction SilentlyContinue
$t = @($r | ForEach-Object { [double]$_.ResponseTime })
$t | ForEach-Object { $_ } | Out-File -FilePath (Join-Path $g0 "G0_rtt_laptop_pi.csv") -Encoding utf8
$s = $t | Sort-Object
Log ("RTT ms: recibidos={0}/{1} perdidos={2} min={3} p50={4} p95={5} max={6}" -f $t.Count, $PingN, ($PingN - $t.Count), $s[0], (Pct $s 50), (Pct $s 95), $s[-1])
(w32tm /query /status 2>&1) | Out-File -FilePath (Join-Path $g0 "G0_reloj_laptop.txt") -Encoding utf8
Log "estado del reloj del laptop guardado (w32tm)"

Log "== $(Get-Date -Format o) PASO 5: reposo de $ReposoSegundos s sin trafico, luego baseline de $BaselineSegundos s =="
Start-Sleep -Seconds $ReposoSegundos
Write-Host "Baseline en curso (~$([math]::Round($BaselineSegundos/60,1)) min). Teclea la contrasena y NO uses la Pi ni la red pesada."
$base = Join-Path $g0 "B-002_idle_baseline.csv"
ssh -q -o ServerAliveInterval=30 $pi "bash ~/telemetry.sh $BaselineSegundos" 2>&1 | Out-File -FilePath $base -Encoding utf8
$h = (Get-FileHash -Algorithm SHA256 $base).Hash.ToLower()
$n = (Get-Content $base | Where-Object { $_ -match '^\d+,' }).Count
Log "baseline: $n muestras, SHA-256 $h"
Log "== FIN. Resultados en $g0 =="
