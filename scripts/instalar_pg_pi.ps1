# Instala PostgreSQL (apt) en la Pi, acotado, y crea el rol/BD de la prueba.
# - Genera una contrasena DESECHABLE para el rol 'edgebench' y la guarda SOLO en artifacts\pg\dsn.txt (fuera de Git).
# - Corre 'sudo bash pi_pg_install.sh' en la Pi (si sudo pide contrasena, es la de edgelab).
# Contrasena de edgelab por SSH: 2 veces (copiar script, instalar). Salida: results/raw/postgres/PG_instalacion_salida.txt (UTF-8)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$ev = Join-Path $repo "results\raw\postgres"
$art = Join-Path $repo "artifacts\pg"
$out = Join-Path $ev "PG_instalacion_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
New-Item -ItemType Directory -Force -Path $ev, $art | Out-Null
"" | Out-File -FilePath $out -Encoding utf8

$pw = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object { [char]$_ })
"postgresql://edgebench:$pw@127.0.0.1:5433/edgebench" | Out-File -FilePath (Join-Path $art "dsn.txt") -Encoding ascii
Log "== $(Get-Date -Format o) PASO 1: copiar script de instalacion =="
scp scripts\pi_pg_install.sh "${pi}:" 2>&1 | ForEach-Object { Log "$_" }
Log "== $(Get-Date -Format o) PASO 2: instalar PostgreSQL por apt y acotarlo =="
ssh -t $pi "sudo bash ~/pi_pg_install.sh $pw" 2>&1 | ForEach-Object { Log ("$_" -replace $pw, "***") }
Log "== FIN. DSN desechable guardado en artifacts\pg\dsn.txt (fuera de Git). Salida en $out =="
