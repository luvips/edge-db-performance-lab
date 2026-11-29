# Cierra la etapa MongoDB (candidato B): apagado limpio, copia de evidencia y binario al PC, verificacion de hashes
# y, SOLO si todo coincide, borra ~/trials en la Pi y verifica que no queda nada de MongoDB.
# Contrasena de edgelab: 3 veces (apagado+paquete, copia, limpieza). Salida: results/raw/mongo_candidates/B_limpieza_salida.txt (UTF-8)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$esperado = "8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897"   # SHA-256 del tarball de B calculado en la Pi
$ev = Join-Path $repo "results\raw\mongo_candidates"
$art = Join-Path $repo "artifacts\mongo-B"
$out = Join-Path $ev "B_limpieza_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
New-Item -ItemType Directory -Force -Path $ev, $art | Out-Null
"" | Out-File -FilePath $out -Encoding utf8

Log "== $(Get-Date -Format o) PASO 1: apagado limpio de mongod y empaquetado de evidencia en la Pi =="
$r1 = 'cd ~/trials/B-armv8a-7.3.4 && x/mongodb/bin/mongod --dbpath $PWD/data --shutdown; sleep 3; (pgrep -a mongod || echo sin_mongod_tras_apagar); tar czf ~/evidencia_B.tgz mongod.log feas_monitor.csv mongodb-v7.3.4-aarch64.txz && sha256sum ~/evidencia_B.tgz'
$res1 = ssh $pi $r1 2>&1 | ForEach-Object { "$_" }
$res1 | ForEach-Object { Log $_ }
$remoteHash = ($res1 | Where-Object { $_ -match '^[0-9a-f]{64}\s' } | Select-Object -Last 1)
if (-not $remoteHash) { Log "No se obtuvo el hash del paquete remoto. NO se borra nada."; exit 1 }
$remoteHash = ($remoteHash -split '\s+')[0]

Log "== $(Get-Date -Format o) PASO 2: copiar el paquete al PC y verificar =="
$bundle = Join-Path $art "evidencia_B.tgz"
scp "${pi}:evidencia_B.tgz" $bundle 2>&1 | ForEach-Object { Log $_ }
$localHash = (Get-FileHash -Algorithm SHA256 $bundle).Hash.ToLower()
Log "hash paquete remoto=$remoteHash local=$localHash"
if ($localHash -ne $remoteHash) { Log "El paquete NO coincide. NO se borra nada."; exit 1 }
tar -xzf $bundle -C $art
$tarHash = (Get-FileHash -Algorithm SHA256 (Join-Path $art "mongodb-v7.3.4-aarch64.txz")).Hash.ToLower()
Log "hash tarball de MongoDB B: $tarHash (esperado $esperado)"
if ($tarHash -ne $esperado) { Log "El tarball NO coincide con el hash registrado. NO se borra nada."; exit 1 }
Copy-Item (Join-Path $art "mongod.log") (Join-Path $ev "B_mongod_final.log") -Force
Copy-Item (Join-Path $art "feas_monitor.csv") (Join-Path $ev "B_feas_monitor.csv") -Force
Log "Evidencia copiada: B_mongod_final.log, B_feas_monitor.csv. Binario en artifacts\mongo-B (fuera de Git)."

Log "== $(Get-Date -Format o) PASO 3: limpieza en la Pi y verificacion =="
$r3 = 'pkill -x mongod; rm -rf ~/trials ~/evidencia_B.tgz; echo VERIFICACION:; (pgrep -a mongo || echo sin_procesos_mongo); (ls -d ~/trials 2>/dev/null || echo trials_borrado); (ss -ltn | grep -E ":27017\b" || echo puerto_27017_libre); (systemctl list-units --all 2>/dev/null | grep -i mongo || echo sin_unidades_mongo); (dpkg -l 2>/dev/null | grep -i mongo || echo sin_paquetes_mongo); df -h / | tail -1'
ssh $pi $r3 2>&1 | ForEach-Object { Log "$_" }
Log "== FIN. Salida guardada en $out =="
