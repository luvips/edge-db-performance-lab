# ETAPA A (MongoDB candidato B) - instalacion verificada + PILOTO. Sin contrasena (usa la clave SSH id_edgelab).
# Antes: cable USB de datos DESCONECTADO, Pi en reposo, sin otra tarea pesada en el laptop, laptop con el reloj sincronizado.
# Hace: (1) verifica el hash del binario en el PC y en la Pi, (2) lo instala y arranca mongod con el monitor de la Pi,
#       (3) carga y valida el dataset (feasibility, con --expect-version 7.3.4), (4) corre el piloto Q1 y Q2 x -Reps repeticiones,
#       (5) recoge evidencia. Se DETIENE en la primera corrida que no termine 'completed' (no se esconde ni se reintenta).
# Salidas: results/raw/pilot/A_mongo_piloto_salida.txt, results/raw/runs.csv, results/raw/runs/<run_id>/ (telemetria y operaciones).
# PROTOCOLO CORREGIDO (2026-11-28): en el runner "cooldown_s" es carga que SIGUE despues de la ventana, NO un reposo. Aqui se pasa --cooldown-s $CooldownS (10 s)
# y ENTRE corridas la Pi descansa SIN carga hasta bajar a -RestoTempC (46 C) o hasta el tope -RestoMaxS (150 s); se registra la temperatura real.
# NOTA: -OpTimeoutMs 10000 es SOLO del piloto (el runner exige un valor); el definitivo se fija con las latencias medidas.
# NOTA: el monitor de la Pi (5 s) queda activo como parada de seguridad; su sobrecarga NO esta medida y forma parte de la condicion.
param([int]$Size = 10000, [int]$Reps = 3, [int]$RepInicial = 1, [string[]]$Consultas = @("Q1", "Q2"), [int]$OpTimeoutMs = 10000, [string]$DeviceId = "rpi-zero2w-01", [int]$MeasureS = 60, [int]$CooldownS = 10,
      [double]$RestoTempC = 46, [int]$RestoMaxS = 150, [string]$Etiqueta = "final", [switch]$SaltarInstalacion, [switch]$IgnorarUSB)
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$piIp = "192.168.100.16"
$localPort = 27018
$dir = "trials/B-armv8a-7.3.4"
$tar = Join-Path $repo "artifacts\mongo-B\mongodb-v7.3.4-aarch64.txz"
$hashEsperado = "8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897"
$outDir = Join-Path $repo "results\raw\pilot"
$out = Join-Path $outDir "A_mongo_${Etiqueta}_${Size}_salida.txt"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
"" | Out-File -FilePath $out -Encoding utf8
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host $t }
function Pi($cmd) { ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 $pi $cmd 2>&1 | ForEach-Object { ("$_" -replace "`r", "") } }
function EsperarReposo {
    $t0 = Get-Date
    while ($true) {
        $tt = ((Pi "vcgencmd measure_temp") -join "") -replace "[^0-9.]", ""
        $v = 0.0
        [void][double]::TryParse($tt, [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$v)
        $seg = [int]((Get-Date) - $t0).TotalSeconds
        if ($v -gt 0 -and $v -le $RestoTempC) { Log "reposo: temp=$v C tras $seg s (objetivo <= $RestoTempC C)"; return }
        if ($seg -ge $RestoMaxS) { Log "reposo: TOPE de $RestoMaxS s alcanzado; temp=$v C > $RestoTempC C (se anota y se sigue)"; return }
        Start-Sleep -Seconds 10
    }
}
function Salir($msg, $code) { Log $msg; try { if ($script:p) { Stop-Process -Id $script:p.Id -Force -ErrorAction SilentlyContinue } } catch {}; exit $code }

Log "== $(Get-Date -Format o) PASO 0: comprobaciones previas =="
$usb = Test-Connection -ComputerName 10.12.194.1 -Count 1 -Quiet -ErrorAction SilentlyContinue
if ($usb -and -not $IgnorarUSB) { Salir "10.12.194.1 (USB gadget) RESPONDE: desconecta el cable de datos y repite." 1 }
$ok = (Pi "echo ok") -join ""
if ($ok -ne "ok") { Salir "No hay acceso SSH por clave a la Pi ($ok). Revisa la clave id_edgelab y que la Pi este encendida." 1 }
if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { Salir "El puerto local $localPort ya esta ocupado (un tunel anterior). Cierra ese ssh.exe desde el Administrador de tareas y repite." 1 }
if (-not (Test-Path $tar)) { Salir "No existe $tar" 1 }
$hl = (Get-FileHash -Algorithm SHA256 $tar).Hash.ToLower()
Log "SHA-256 del binario en el PC: $hl (esperado $hashEsperado)"
if ($hl -ne $hashEsperado) { Salir "El hash del PC NO coincide. No se instala nada." 1 }
Log "Estado de la Pi antes de empezar:"
Pi "echo temp=`$(vcgencmd measure_temp) throttled=`$(vcgencmd get_throttled) gobernador=`$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) uptime=`$(uptime -p); free -m | sed -n 2p; df -h / | tail -1; pgrep -a -i 'mongo|postgres' || echo sin_motores_corriendo" | ForEach-Object { Log $_ }

if (-not $SaltarInstalacion) {
    Log "== $(Get-Date -Format o) PASO 1: copiar binario y scripts a la Pi (31 MB por Wi-Fi) =="
    Pi "mkdir -p ~/$dir" | Out-Null
    scp -o BatchMode=yes $tar "${pi}:mongodb-v7.3.4-aarch64.txz" 2>&1 | ForEach-Object { Log "$_" }
    scp -o BatchMode=yes scripts\pi_monitor_feas.sh scripts\pi_collect_feas.sh scripts\pi_start_feas.sh "${pi}:${dir}/" 2>&1 | ForEach-Object { Log "$_" }
    Log "== $(Get-Date -Format o) PASO 2: hash en la Pi y extraccion =="
    $hp = ((Pi "sha256sum ~/mongodb-v7.3.4-aarch64.txz") -join "").Split(" ")[0].ToLower()
    Log "SHA-256 en la Pi: $hp"
    if ($hp -ne $hashEsperado) { Salir "El hash en la Pi NO coincide (copia danada). Se detiene antes de extraer." 1 }
    Pi "mkdir -p ~/$dir/x && tar -xJf ~/mongodb-v7.3.4-aarch64.txz -C ~/$dir/x && ~/$dir/x/mongodb/bin/mongod --version | head -1" | ForEach-Object { Log $_ }
}

Log "== $(Get-Date -Format o) PASO 3: arrancar mongod y el monitor de la Pi =="
Pi "bash ~/$dir/pi_start_feas.sh" | ForEach-Object { Log $_ }
$script:p = Start-Process -FilePath "ssh" -ArgumentList @("-N", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15", "-L", "${localPort}:127.0.0.1:27017", $pi) -PassThru -WindowStyle Hidden
$up = $false
for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Seconds 2; if ($script:p.HasExited) { break }; if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $up = $true; break } }
if (-not $up) { Salir "El tunel no se abrio. No se ejecuto nada mas." 1 }
Start-Sleep -Seconds 8
$env:EDGEBENCH_MONGO_URI = "mongodb://127.0.0.1:$localPort"

Log "== $(Get-Date -Format o) PASO 4: cargar y validar $Size documentos (feasibility, --expect-version 7.3.4) =="
python -m edgebench feasibility --engine mongo --size $Size --confirm-reset --expect-version 7.3.4 2>&1 | ForEach-Object { Log "$_" }
if ($LASTEXITCODE -ne 0) { Salir "La carga/validacion NO paso. No se corre el piloto." 1 }

Log "== $(Get-Date -Format o) PASO 5: piloto Q1 y Q2 x $Reps repeticiones (1 cliente, size $Size, timeout de piloto $OpTimeoutMs ms) =="
$fallo = $false
foreach ($q in $Consultas) {
    for ($r = $RepInicial; $r -le $Reps; $r++) {
        EsperarReposo
        Log "-- $(Get-Date -Format o) corrida $q r$r (measure $MeasureS s, cooldown $CooldownS s) --"
        python -m edgebench run --engine mongo --query $q --size $Size --run-number $r --device-id $DeviceId --host $piIp --op-timeout-ms $OpTimeoutMs --measure-s $MeasureS --cooldown-s $CooldownS 2>&1 | ForEach-Object { Log "$_" }
        if ($LASTEXITCODE -ne 0) { $fallo = $true; Log "La corrida $q r$r NO termino 'completed'. Se detiene el piloto (no se reintenta ni se omite)."; break }
    }
    if ($fallo) { break }
}

Log "== $(Get-Date -Format o) PASO 6: evidencia de la Pi y cierre =="
Pi "bash ~/$dir/pi_collect_feas.sh" | ForEach-Object { Log $_ }
Pi "echo temp=`$(vcgencmd measure_temp) throttled=`$(vcgencmd get_throttled); pgrep -a mongod || echo mongod_no_corre" | ForEach-Object { Log $_ }
try { Stop-Process -Id $script:p.Id -Force -ErrorAction SilentlyContinue } catch {}
Log "== FIN (fallo=$fallo). mongod queda corriendo en la Pi. Salida: $out =="
if ($fallo) { exit 1 } else { exit 0 }
