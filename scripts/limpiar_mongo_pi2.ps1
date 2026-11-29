# Cierra la etapa MongoDB (candidato B, disposicion de la Etapa A): apagado limpio, copia de mongod.log y del monitor al PC con hash,
# y SOLO si todo coincide borra ~/trials y el tarball de la Pi y verifica que no queda nada de MongoDB. Sin contrasena (clave SSH).
# Salida: results/raw/mongo_candidates/A_limpieza_salida.txt (UTF-8). El tarball ya esta verificado en artifacts\mongo-B (no se vuelve a copiar).
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$ev = Join-Path $repo "results\raw\mongo_candidates"
$art = Join-Path $repo "artifacts\mongo-B"
$out = Join-Path $ev "A_limpieza_salida.txt"
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
New-Item -ItemType Directory -Force -Path $ev, $art | Out-Null
"" | Out-File -FilePath $out -Encoding utf8

Log "== $(Get-Date -Format o) PASO 1: apagado limpio de mongod y empaquetado de evidencia en la Pi =="
$r1 = 'cd ~/trials/B-armv8a-7.3.4 && x/mongodb/bin/mongod --dbpath $PWD/data --shutdown; sleep 3; (pgrep -a mongod || echo sin_mongod_tras_apagar); [ -f feas_monitor.pid ] && kill $(cat feas_monitor.pid) 2>/dev/null; tar czf ~/evidencia_A.tgz mongod.log feas_monitor.csv && sha256sum ~/evidencia_A.tgz'
$res1 = ssh -o BatchMode=yes $pi $r1 2>&1 | ForEach-Object { "$_" }
$res1 | ForEach-Object { Log $_ }
$remoteHash = ($res1 | Where-Object { $_ -match '^[0-9a-f]{64}\s' } | Select-Object -Last 1)
if (-not $remoteHash) { Log "No se obtuvo el hash del paquete remoto. NO se borra nada."; exit 1 }
$remoteHash = ($remoteHash -split '\s+')[0]

Log "== $(Get-Date -Format o) PASO 2: copiar el paquete al PC y verificar =="
$bundle = Join-Path $art "evidencia_A.tgz"
scp -o BatchMode=yes "${pi}:evidencia_A.tgz" $bundle 2>&1 | ForEach-Object { Log $_ }
$localHash = (Get-FileHash -Algorithm SHA256 $bundle).Hash.ToLower()
Log "hash paquete remoto=$remoteHash local=$localHash"
if ($localHash -ne $remoteHash) { Log "El paquete NO coincide. NO se borra nada."; exit 1 }
$tmp = Join-Path $art "extra_A"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
tar -xzf $bundle -C $tmp
Copy-Item (Join-Path $tmp "mongod.log") (Join-Path $ev "A_mongod_final.log") -Force
Copy-Item (Join-Path $tmp "feas_monitor.csv") (Join-Path $ev "A_feas_monitor.csv") -Force
Log ("A_mongod_final.log SHA-256 " + (Get-FileHash -Algorithm SHA256 (Join-Path $ev "A_mongod_final.log")).Hash.ToLower())
Log ("A_feas_monitor.csv SHA-256 " + (Get-FileHash -Algorithm SHA256 (Join-Path $ev "A_feas_monitor.csv")).Hash.ToLower())
$tarHash = (Get-FileHash -Algorithm SHA256 (Join-Path $art "mongodb-v7.3.4-aarch64.txz")).Hash.ToLower()
Log "tarball de MongoDB B en el PC: $tarHash (esperado 8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897)"
if ($tarHash -ne "8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897") { Log "El tarball NO coincide. NO se borra nada."; exit 1 }

Log "== $(Get-Date -Format o) PASO 3: limpieza en la Pi y verificacion =="
$r3 = 'pkill -x mongod; rm -rf ~/trials ~/evidencia_A.tgz ~/mongodb-v7.3.4-aarch64.txz; echo VERIFICACION:; (pgrep -a mongo || echo sin_procesos_mongo); (ls -d ~/trials 2>/dev/null || echo trials_borrado); (ss -ltn | grep ":27017 " || echo puerto_27017_libre); (dpkg -l 2>/dev/null | grep -i mongo || echo sin_paquetes_mongo); df -h / | tail -1'
ssh -o BatchMode=yes $pi $r3 2>&1 | ForEach-Object { Log "$_" }
Log "== FIN. Salida guardada en $out =="
