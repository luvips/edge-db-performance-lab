# ETAPA B (PostgreSQL 17 JSONB) - corridas con el MISMO protocolo que MongoDB. Requiere instalar_pg_pi.ps1 hecho antes. Sin contrasena (usa la clave SSH id_edgelab).
# Antes: cable USB de datos DESCONECTADO, Pi en reposo, sin otra tarea pesada en el laptop, laptop con el reloj sincronizado.
# Hace: (1) arranca el monitor de la Pi y abre el tunel a PostgreSQL (puerto local 5433), (2) carga y valida el dataset (feasibility, --expect-version 17),
#       (3) corre Q1 y Q2 x -Reps repeticiones con reposo real entre corridas, (4) recoge evidencia. Se DETIENE en la primera corrida que no termine
#       'completed' (no se esconde ni se reintenta). El monitor de la Pi NO puede detener PostgreSQL (sin sudo -n): la parada de seguridad es la del runner en el PC.
# Usa el DSN desechable de artifacts\pg\dsn.txt (no se imprime).
# PROTOCOLO CORREGIDO (2026-11-28): en el runner "cooldown_s" es carga que SIGUE despues de la ventana, NO un reposo. Aqui se pasa --cooldown-s $CooldownS (10 s)
# y ENTRE corridas la Pi descansa SIN carga hasta bajar a -RestoTempC (46 C) o hasta el tope -RestoMaxS (150 s); se registra la temperatura real.
# NOTA: -OpTimeoutMs 10000 es SOLO del piloto (el runner exige un valor); el definitivo se fija con las latencias medidas.
# NOTA: el monitor de la Pi (5 s) queda activo como parada de seguridad; su sobrecarga NO esta medida y forma parte de la condicion.
param([int]$Size = 10000, [int]$Reps = 3, [int]$RepInicial = 1, [string[]]$Consultas = @("Q1", "Q2"), [int]$OpTimeoutMs = 10000, [string]$DeviceId = "rpi-zero2w-01", [int]$MeasureS = 60, [int]$CooldownS = 10,
      [double]$RestoTempC = 46, [int]$RestoMaxS = 150, [string]$Etiqueta = "final", [switch]$IgnorarUSB)
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$pi = "edgelab@192.168.100.16"
$piIp = "192.168.100.16"
$localPort = 5433
$dir = "trials/PG"
$dsnFile = Join-Path $repo "artifacts\pg\dsn.txt"
$outDir = Join-Path $repo "results\raw\pilot"
$out = Join-Path $outDir "B_pg_${Etiqueta}_${Size}_salida.txt"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
"" | Out-File -FilePath $out -Encoding utf8
function Log($t) { $t | Out-File -FilePath $out -Append -Encoding utf8; Write-Host ($t -replace "postgresql://[^@\s]*@", "postgresql://***@") }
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
if ($ok -ne "ok") { Salir "No hay acceso SSH por clave a la Pi ($ok)." 1 }
if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { Salir "El puerto local $localPort ya esta ocupado (un tunel anterior). Cierra ese ssh.exe desde el Administrador de tareas y repite." 1 }
if (-not (Test-Path $dsnFile)) { Salir "Falta artifacts\pg\dsn.txt: ejecuta primero instalar_pg_pi.ps1" 1 }
Log "Estado de la Pi antes de empezar:"
Pi "echo temp=`$(vcgencmd measure_temp) throttled=`$(vcgencmd get_throttled) gobernador=`$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) uptime=`$(uptime -p); free -m | sed -n 2p; df -h / | tail -1; pg_lsclusters; (pgrep -a mongo || echo sin_mongo)" | ForEach-Object { Log $_ }

Log "== $(Get-Date -Format o) PASO 1: scripts de monitor, PostgreSQL y tunel =="
scp -o BatchMode=yes scripts\pi_monitor_feas.sh scripts\pi_collect_feas.sh scripts\pi_start_pg.sh "${pi}:" 2>&1 | ForEach-Object { Log "$_" }
Pi "bash ~/pi_start_pg.sh" | ForEach-Object { Log $_ }
$script:p = Start-Process -FilePath "ssh" -ArgumentList @("-N", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15", "-L", "${localPort}:127.0.0.1:5432", $pi) -PassThru -WindowStyle Hidden
$up = $false
for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Seconds 2; if ($script:p.HasExited) { break }; if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $localPort -WarningAction SilentlyContinue).TcpTestSucceeded) { $up = $true; break } }
if (-not $up) { Salir "El tunel no se abrio. No se ejecuto nada mas." 1 }
Start-Sleep -Seconds 5
$env:EDGEBENCH_PG_DSN = (Get-Content $dsnFile -Raw).Trim()

Log "== $(Get-Date -Format o) PASO 2: cargar y validar $Size documentos (feasibility, --expect-version 17) =="
python -m edgebench feasibility --engine postgres --size $Size --confirm-reset --expect-version 17 2>&1 | ForEach-Object { Log "$_" }
if ($LASTEXITCODE -ne 0) { Salir "La carga/validacion NO paso. No se corren las mediciones." 1 }

Log "== $(Get-Date -Format o) PASO 3: Q1 y Q2 x $Reps repeticiones (1 cliente, size $Size, measure $MeasureS s, cooldown $CooldownS s, timeout $OpTimeoutMs ms) =="
$fallo = $false
foreach ($q in $Consultas) {
    for ($r = $RepInicial; $r -le $Reps; $r++) {
        EsperarReposo
        Log "-- $(Get-Date -Format o) corrida $q r$r (measure $MeasureS s, cooldown $CooldownS s) --"
        python -m edgebench run --engine postgres --query $q --size $Size --run-number $r --device-id $DeviceId --host $piIp --op-timeout-ms $OpTimeoutMs --measure-s $MeasureS --cooldown-s $CooldownS 2>&1 | ForEach-Object { Log "$_" }
        if ($LASTEXITCODE -ne 0) { $fallo = $true; Log "La corrida $q r$r NO termino 'completed'. Se detiene (no se reintenta ni se omite)."; break }
    }
    if ($fallo) { break }
}

Log "== $(Get-Date -Format o) PASO 4: evidencia de la Pi y cierre =="
Pi "bash ~/pi_collect_feas.sh ~/trials/PG" | ForEach-Object { Log $_ }
Pi "echo temp=`$(vcgencmd measure_temp) throttled=`$(vcgencmd get_throttled); pg_lsclusters" | ForEach-Object { Log $_ }
try { Stop-Process -Id $script:p.Id -Force -ErrorAction SilentlyContinue } catch {}
Log "== FIN (fallo=$fallo). PostgreSQL queda corriendo en la Pi. Salida: $out =="
if ($fallo) { exit 1 } else { exit 0 }
