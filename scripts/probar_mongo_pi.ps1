# Prueba de factibilidad F-MDB-001 (fase inicial) de MongoDB candidato B contra la Raspberry Pi.
# Pide la contrasena de edgelab UNA vez (en la ventana del tunel). No guarda contrasenas.
# Salida completa: results/raw/mongo_candidates/B_feasibility_salida.txt
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$localPort = 27018
$out = Join-Path $repo "results\raw\mongo_candidates\B_feasibility_salida.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null

# Orden remoto: arranca mongod 7.3.4 si no esta corriendo, muestra estado y deja la sesion abierta (2 h) para el tunel.
$remote = 'cd ~/trials/B-armv8a-7.3.4 && (pgrep -x mongod >/dev/null || (mkdir -p data && x/mongodb/bin/mongod --dbpath $PWD/data --bind_ip 127.0.0.1 --port 27017 --wiredTigerCacheSizeGB 0.25 --logpath $PWD/mongod.log --fork >/dev/null)); sleep 3; echo ESTADO_PI; pgrep -a mongod; vcgencmd measure_temp; free -m | sed -n 2p; echo TUNEL_ABIERTO_NO_CIERRES_ESTA_VENTANA; sleep 7200'

Write-Host "Se abrira una ventana con SSH. Teclea ahi la contrasena de edgelab. NO la cierres hasta terminar."
$p = Start-Process -FilePath "ssh" -ArgumentList @("-L", "${localPort}:127.0.0.1:27017", $pi, "`"$remote`"") -PassThru

# Espera hasta 3 minutos a que el puerto local del tunel acepte conexiones
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    if ($p.HasExited) { break }
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $ok = $true; break }
}
if (-not $ok) { Write-Host "El tunel no se abrio (contrasena incorrecta o SSH cerrado). No se ejecuto nada."; exit 1 }
Start-Sleep -Seconds 8   # margen para que mongod termine de arrancar

$env:EDGEBENCH_MONGO_URI = "mongodb://127.0.0.1:$localPort"
"== $(Get-Date -Format o) feasibility initial, expect 7.3.4, endpoint 127.0.0.1:$localPort (tunel a la Pi) ==" | Tee-Object -FilePath $out
python -m edgebench feasibility --engine mongo --size 1000 --confirm-reset --expect-version 7.3.4 2>&1 | Tee-Object -FilePath $out -Append
Write-Host ""
Write-Host "Listo. Resultado guardado en $out. Puedes cerrar la ventana de SSH (o dejarla para la prueba de reinicio)."
