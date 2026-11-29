# EXPERIMENTO COMPLETO SIN INTERVENCION: instalar MongoDB -> medir -> limpiar -> instalar PostgreSQL -> medir -> limpiar.
# Pide la contrasena de sudo de edgelab UNA sola vez (queda solo en memoria; no se imprime, no se guarda, no se cambia sudoers).
# Uso (PowerShell, desde la raiz del repo):
#   .\scripts\experimento_completo.ps1 -DryRun          # solo comprueba todo y muestra el plan; no instala ni mide nada
#   .\scripts\experimento_completo.ps1                  # preset Faltantes (completa celdas a n=5), MongoDB y luego PostgreSQL
#   .\scripts\experimento_completo.ps1 -Preset Todo     # matriz completa 1k/5k/10k/25k/50k x Q1/Q2 x n=5, desde cero
#   .\scripts\experimento_completo.ps1 -SoloMongo | -SoloPG
# Requisitos: cable USB de datos desconectado, el PC NO debe dormirse (el script lo impide mientras corre), clave SSH id_edgelab ya funcional.
# Seguridad: cualquier corrida que no termine 'completed' DETIENE todo y deja el motor instalado para inspeccionarlo (no se purga nada).
# Las celdas completadas aqui provienen de OTRA sesion (motor reinstalado): se documenta como entrega extemporanea (DEV-004).
param(
    [ValidateSet("Faltantes", "Todo", "Reanudar")][string]$Preset = "Faltantes",
    [switch]$DryRun, [switch]$PgYaInstalado, [switch]$SoloMongo, [switch]$SoloPG, [switch]$IgnorarUSB,
    [string]$Pi = "edgelab@192.168.100.16"
)
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$stamp = Get-Date -Format "yyyyMMdd_HHmm"
$piIp = ($Pi -split "@")[1]
$hashMongo = "8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897"
$tarMongo = Join-Path $repo "artifacts\mongo-B\mongodb-v7.3.4-aarch64.txz"
$outDir = Join-Path $repo "results\raw\pilot"
$tmpDir = Join-Path $repo "artifacts\tmp"
$pgArt = Join-Path $repo "artifacts\pg"
$evPg = Join-Path $repo "results\raw\postgres"
$evMongo = Join-Path $repo "results\raw\mongo_candidates"
New-Item -ItemType Directory -Force -Path $outDir, $tmpDir, $pgArt, $evPg, $evMongo | Out-Null
$master = Join-Path $outDir "experimento_completo_$stamp.txt"
$script:pw = ""
function Log($t) { $s = "$t"; if ($script:pw) { $s = $s.Replace($script:pw, "***") }; $s = $s -replace "postgresql://[^@\s]*@", "postgresql://***@"; $s | Out-File -FilePath $master -Append -Encoding utf8; Write-Host $s }
function PiCmd($cmd) { ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 $Pi $cmd 2>&1 | ForEach-Object { ("$_" -replace "`r", "") } }

# ---------- plan ----------
function P($m, $s, $ms, $ri, $rf, $q) { return @{ Motor = $m; Size = $s; MeasureS = $ms; RepIni = $ri; Reps = $rf; Q = $q } }
if ($Preset -eq "Reanudar") {
    # Tras el corte del 2026-11-29: PostgreSQL sigue instalado en la Pi; faltan 5k Q2 r5, 25k r4-r5 y 50k Q2 r1-r2.
    $PgYaInstalado = $true
    $plan = @((P "pg" 5000 60 5 5 "Q2"), (P "pg" 25000 120 4 5 ""), (P "pg" 50000 150 1 2 "Q2"))
} elseif ($Preset -eq "Faltantes") {
    $plan = @(
        (P "mongo" 1000 60 1 5 ""), (P "mongo" 5000 60 1 5 ""), (P "mongo" 25000 120 1 5 ""), (P "mongo" 50000 150 4 5 ""),
        (P "pg" 1000 60 1 5 ""), (P "pg" 5000 60 4 5 ""), (P "pg" 25000 120 4 5 ""), (P "pg" 50000 150 1 2 "Q2")
    )
} else {
    $plan = @()
    foreach ($m in @("mongo", "pg")) { foreach ($s in @(1000, 5000, 10000, 25000, 50000)) {
        $ms = 60; if ($s -eq 25000) { $ms = 120 }; if ($s -eq 50000) { $ms = 150 }
        $plan += , (P $m $s $ms 1 5 "") } }
}
if ($SoloMongo) { $plan = $plan | Where-Object { $_.Motor -eq "mongo" } }
if ($SoloPG) { $plan = $plan | Where-Object { $_.Motor -eq "pg" } }
$minPorRun = @{ 1000 = 2.4; 5000 = 2.5; 10000 = 2.4; 25000 = 4.2; 50000 = 5.3 }
function NRuns($p) { $nq = 2; if ($p.Q) { $nq = 1 }; return ($p.Reps - $p.RepIni + 1) * $nq }
function Minutos($p) { return [math]::Ceiling((NRuns $p) * $minPorRun[[int]$p.Size] + 4) }
$motores = @("mongo", "pg") | Where-Object { $m = $_; ($plan | Where-Object { $_.Motor -eq $m }).Count -gt 0 }

# ---------- utilidades ----------
$sig = '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
Add-Type -MemberDefinition $sig -Name Pwr -Namespace Win32 -ErrorAction SilentlyContinue
function NoDormir($on) { if ($on) { [void][Win32.Pwr]::SetThreadExecutionState([uint32]2147483649) } else { [void][Win32.Pwr]::SetThreadExecutionState([uint32]2147483648) } }
function CerrarTuneles {
    foreach ($port in @(27018, 5433)) {
        $c = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        foreach ($x in $c) { $pr = Get-Process -Id $x.OwningProcess -ErrorAction SilentlyContinue
            if ($pr -and $pr.ProcessName -eq "ssh") { Log "cerrando tunel ssh viejo (pid $($pr.Id), puerto $port)"; Stop-Process -Id $pr.Id -Force -ErrorAction SilentlyContinue } }
    }
}
function SshSudo([string]$remoteCmd) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = "ssh"
    $psi.Arguments = "-o BatchMode=yes $Pi `"sudo -S -p '' $remoteCmd 2>&1`""
    $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    $p.StandardInput.Write($script:pw + "`n"); $p.StandardInput.Close()
    $txt = $p.StandardOutput.ReadToEnd(); $p.WaitForExit()
    $lines = @($txt -split "`r?`n" | Where-Object { $_ -ne "" })
    return @{ Code = $p.ExitCode; Lines = $lines }
}
function PonerScript($nombre, $contenido) {
    $f = Join-Path $tmpDir $nombre
    [System.IO.File]::WriteAllText($f, ($contenido -replace "`r`n", "`n"), (New-Object System.Text.UTF8Encoding $false))
    scp -o BatchMode=yes $f "${Pi}:/home/edgelab/$nombre" 2>&1 | ForEach-Object { Log "$_" }
}
function Respaldar($archivos) {
    foreach ($a in $archivos) { if (Test-Path $a) { $d = [System.IO.Path]::GetDirectoryName($a); $n = [System.IO.Path]::GetFileNameWithoutExtension($a); $e = [System.IO.Path]::GetExtension($a)
        Copy-Item $a (Join-Path $d "${n}_previo_$stamp$e") -Force; Log "respaldo: ${n}_previo_$stamp$e" } }
}
function Paso($nombre, $archivo, $argumentos, $timeoutMin) {
    Log "`n##### $(Get-Date -Format o) PASO: $nombre (limite $timeoutMin min) #####"
    $pr = Start-Process -FilePath "powershell" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$archivo`" $argumentos" -PassThru -NoNewWindow
    $h = $pr.Handle
    if (-not $pr.WaitForExit($timeoutMin * 60000)) {
        Log "TIEMPO LIMITE superado en '$nombre'. Se mata el proceso y los tuneles."
        taskkill /T /F /PID $pr.Id 2>&1 | Out-Null; CerrarTuneles; return 124
    }
    $pr.WaitForExit()
    return $pr.ExitCode
}
function Abortar($msg) { Log "`n!!! ABORTADO: $msg"; Log "El motor queda instalado en la Pi para inspeccion. No se purgo nada."; CerrarTuneles; NoDormir $false; exit 1 }
function ProbarSudo { $r = SshSudo "true"; return ($r.Code -eq 0) }

# ---------- precomprobaciones ----------
Log "== $(Get-Date -Format o) EXPERIMENTO COMPLETO (preset $Preset, dryrun=$DryRun) =="
$fallos = 0
$usb = Test-Connection -ComputerName 10.12.194.1 -Count 1 -Quiet -ErrorAction SilentlyContinue
if ($usb -and -not $IgnorarUSB) { Log "FALLO: 10.12.194.1 (USB gadget) responde: desconecta el cable de datos."; $fallos++ } else { Log "ok: sin USB gadget" }
$ok = (PiCmd "echo ok") -join ""
if ($ok -ne "ok") { Log "FALLO: sin acceso SSH por clave a la Pi ($ok)."; $fallos++ } else { Log "ok: SSH por clave" }
if ($motores -contains "mongo") {
    if (-not (Test-Path $tarMongo)) { Log "FALLO: falta $tarMongo"; $fallos++ }
    else { $hl = (Get-FileHash -Algorithm SHA256 $tarMongo).Hash.ToLower(); if ($hl -ne $hashMongo) { Log "FALLO: hash del tarball de MongoDB no coincide"; $fallos++ } else { Log "ok: hash del tarball de MongoDB" } }
}
python -c "import edgebench" 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Log "FALLO: no se puede importar edgebench (Python/entorno)."; $fallos++ } else { Log "ok: python edgebench" }
CerrarTuneles
foreach ($port in @(27018, 5433)) { if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $port -WarningAction SilentlyContinue).TcpTestSucceeded) { Log "FALLO: puerto local $port ocupado."; $fallos++ } }
Log "Estado Pi: $((PiCmd 'echo temp=$(vcgencmd measure_temp) throttled=$(vcgencmd get_throttled); free -m | sed -n 2p; df -h / | tail -1; pgrep -a -i mongo; pg_lsclusters 2>/dev/null | tail -n +2') -join ' | ')"
$estado = (PiCmd 'pgrep -a -i "mongod|postgres" | head -3; dpkg -l 2>/dev/null | grep -cE "^ii\s+postgresql" ; ls -d ~/trials 2>/dev/null') -join " | "
Log "Residuos previos en la Pi (esperado: vacio/0): $estado"

$minTotal = 0
foreach ($p in $plan) { $minTotal += (Minutos $p) }
$minTotal += 20 * $motores.Count
Log "`nPLAN:"; foreach ($p in $plan) { $q = "Q1+Q2"; if ($p.Q) { $q = $p.Q }; Log ("  {0,-5} {1,6} docs  r{2}-r{3}  {4}  ~{5} min" -f $p.Motor, $p.Size, $p.RepIni, $p.Reps, $q, (Minutos $p)) }
Log "Duracion estimada total: ~$([math]::Round($minTotal / 60, 1)) h (incluye instalacion y limpieza de cada motor)."

# Contrasena de sudo (una vez, solo en memoria)
$sec = Read-Host "Contrasena de sudo de edgelab (solo en memoria, no se guarda)" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
$script:pw = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
if (-not (ProbarSudo)) { Log "FALLO: la contrasena de sudo no funciona."; $fallos++ } else { Log "ok: sudo no interactivo" }
if ($DryRun) { Log "`nDRY-RUN terminado con $fallos fallo(s). No se instalo ni midio nada."; exit $fallos }
if ($fallos -gt 0) { Log "`nHay $fallos fallo(s) en las precomprobaciones. No se inicia."; exit 1 }

NoDormir $true
try {
    # ======================= MONGODB =======================
    if ($motores -contains "mongo") {
        Log "`n######## $(Get-Date -Format o) FASE MONGODB ########"
        $primero = $true
        foreach ($p in ($plan | Where-Object { $_.Motor -eq "mongo" })) {
            $a = "-Size $($p.Size) -MeasureS $($p.MeasureS) -RepInicial $($p.RepIni) -Reps $($p.Reps) -Etiqueta comp_$stamp"
            if ($p.Q) { $a += " -Consultas $($p.Q)" }
            if (-not $primero) { $a += " -SaltarInstalacion" }
            if ($IgnorarUSB) { $a += " -IgnorarUSB" }
            CerrarTuneles
            $rc = Paso "MongoDB $($p.Size) r$($p.RepIni)-r$($p.Reps)" (Join-Path $PSScriptRoot "etapa_a_mongo_piloto.ps1") $a ([int]((Minutos $p) * 1.6 + 15))
            if ($rc -ne 0) { Abortar "MongoDB $($p.Size) termino con codigo $rc" }
            $primero = $false
        }
        Log "`n== $(Get-Date -Format o) Limpieza de MongoDB =="
        Respaldar @((Join-Path $evMongo "A_mongod_final.log"), (Join-Path $evMongo "A_feas_monitor.csv"), (Join-Path $evMongo "A_limpieza_salida.txt"))
        $rc = Paso "Limpieza MongoDB" (Join-Path $PSScriptRoot "limpiar_mongo_pi2.ps1") "" 15
        if ($rc -ne 0) { Abortar "La limpieza de MongoDB fallo (codigo $rc)" }
        $resto = (PiCmd 'pgrep -a mongo; ls -d ~/trials 2>/dev/null') -join ""
        if ($resto) { Abortar "Quedan restos de MongoDB en la Pi: $resto" }
        Log "ok: MongoDB limpio"
        Start-Sleep -Seconds 60
    }

    # ======================= POSTGRESQL =======================
    if ($motores -contains "pg") {
        Log "`n######## $(Get-Date -Format o) FASE POSTGRESQL ########"
        if (-not $PgYaInstalado) {
        Respaldar @((Join-Path $evPg "PG_instalacion_salida.txt"))
        $dbpw = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object { [char]$_ })
        "postgresql://edgebench:$dbpw@127.0.0.1:5433/edgebench" | Out-File -FilePath (Join-Path $pgArt "dsn.txt") -Encoding ascii
        Log "== $(Get-Date -Format o) Instalando PostgreSQL (apt) =="
        scp -o BatchMode=yes (Join-Path $PSScriptRoot "pi_pg_install.sh") "${Pi}:/home/edgelab/pi_pg_install.sh" 2>&1 | ForEach-Object { Log "$_" }
        $r = SshSudo "bash /home/edgelab/pi_pg_install.sh $dbpw"
        $r.Lines | ForEach-Object { Log $_; ($_ -replace $dbpw, "***") | Out-File -FilePath (Join-Path $evPg "PG_instalacion_salida.txt") -Append -Encoding utf8 }
        $v = ($r.Lines -join "`n")
        if ($r.Code -ne 0 -or $v -notmatch "AJUSTES_ACTIVOS" -or $v -notmatch "17\.") { Abortar "La instalacion de PostgreSQL no se confirmo (codigo $($r.Code))." }
        Log "ok: PostgreSQL instalado"
        Start-Sleep -Seconds 30
        } else { Log "PostgreSQL ya instalado: se omite la instalacion y se usa artifacts\pg\dsn.txt" }

        foreach ($p in ($plan | Where-Object { $_.Motor -eq "pg" })) {
            $a = "-Size $($p.Size) -MeasureS $($p.MeasureS) -RepInicial $($p.RepIni) -Reps $($p.Reps) -Etiqueta comp_$stamp"
            if ($p.Q) { $a += " -Consultas $($p.Q)" }
            if ($IgnorarUSB) { $a += " -IgnorarUSB" }
            CerrarTuneles
            $rc = Paso "PostgreSQL $($p.Size) r$($p.RepIni)-r$($p.Reps)" (Join-Path $PSScriptRoot "etapa_b_pg.ps1") $a ([int]((Minutos $p) * 1.6 + 15))
            if ($rc -ne 0) { Abortar "PostgreSQL $($p.Size) termino con codigo $rc" }
        }

        Log "`n== $(Get-Date -Format o) Limpieza de PostgreSQL =="
        Respaldar @((Join-Path $evPg "PG_main.log"), (Join-Path $evPg "PG_feas_monitor.csv"), (Join-Path $evPg "PG_limpieza_salida.txt"))
        $tmpEv = Join-Path $pgArt "evidencia"; New-Item -ItemType Directory -Force -Path $tmpEv | Out-Null
        $cl1 = @'
export HOME=/home/edgelab PAGER=cat
systemctl stop postgresql; sleep 2
pgrep -x postgres || echo sin_postgres_tras_detener
[ -f /home/edgelab/trials/PG/feas_monitor.pid ] && kill $(cat /home/edgelab/trials/PG/feas_monitor.pid) 2>/dev/null
sleep 1
cp /var/log/postgresql/postgresql-17-main.log /home/edgelab/pg_main.log
cp /home/edgelab/trials/PG/feas_monitor.csv /home/edgelab/pg_feas_monitor.csv
chown edgelab:edgelab /home/edgelab/pg_main.log /home/edgelab/pg_feas_monitor.csv
cd /home/edgelab && tar czf evidencia_PG.tgz pg_main.log pg_feas_monitor.csv && chown edgelab:edgelab evidencia_PG.tgz && sha256sum evidencia_PG.tgz
'@
        PonerScript "pg_clean1.sh" $cl1
        $r1 = SshSudo "bash /home/edgelab/pg_clean1.sh"
        $r1.Lines | ForEach-Object { Log $_ }
        $line = ($r1.Lines | Where-Object { $_ -match '^[0-9a-f]{64}\s' } | Select-Object -Last 1)
        if (-not $line) { Abortar "No se obtuvo el hash del paquete de evidencia de PostgreSQL. NO se purga." }
        $remoteHash = ($line -split '\s+')[0]
        $bundle = Join-Path $tmpEv "evidencia_PG.tgz"
        scp -o BatchMode=yes "${Pi}:evidencia_PG.tgz" $bundle 2>&1 | ForEach-Object { Log "$_" }
        $localHash = (Get-FileHash -Algorithm SHA256 $bundle).Hash.ToLower()
        Log "hash paquete remoto=$remoteHash local=$localHash"
        if ($localHash -ne $remoteHash) { Abortar "El paquete de evidencia NO coincide. NO se purga." }
        tar -xzf $bundle -C $tmpEv
        Copy-Item (Join-Path $tmpEv "pg_main.log") (Join-Path $evPg "PG_main.log") -Force
        Copy-Item (Join-Path $tmpEv "pg_feas_monitor.csv") (Join-Path $evPg "PG_feas_monitor.csv") -Force
        Log "Evidencia de PostgreSQL copiada y verificada."
        $cl3 = @'
export HOME=/home/edgelab PAGER=cat DEBIAN_FRONTEND=noninteractive
systemctl disable postgresql 2>&1 | tail -1
apt-get purge -y libpq5 postgresql postgresql-17 postgresql-client-17 postgresql-client-common postgresql-common postgresql-common-dev > /tmp/purge_pg.log 2>&1 && rm -rf /var/lib/postgresql /etc/postgresql /var/log/postgresql
echo PURGA_APT_ULTIMAS:; tail -n 4 /tmp/purge_pg.log
rm -rf /home/edgelab/trials/PG /home/edgelab/evidencia_PG.tgz /home/edgelab/pg_main.log /home/edgelab/pg_feas_monitor.csv /home/edgelab/pi_pg_install.sh /home/edgelab/pi_monitor_feas.sh /home/edgelab/pi_collect_feas.sh /home/edgelab/pi_start_pg.sh /home/edgelab/pg_clean1.sh /tmp/purge_pg.log
rmdir /home/edgelab/trials 2>/dev/null
echo VERIFICACION:
(pgrep -a postgres || echo sin_procesos_postgres)
(ss -ltn | grep -E ':5432 ' || echo puerto_5432_libre)
(dpkg -l 2>/dev/null | grep -E '^ii\s+(postgresql|libpq)' || echo sin_paquetes_postgres_ni_libpq)
(ls -d /etc/postgresql /var/lib/postgresql /var/log/postgresql /home/edgelab/trials 2>&1 | sed 's/^/RESTO: /')
df -h / | tail -1; free -m | sed -n 2p
'@
        PonerScript "pg_clean3.sh" $cl3
        $r3 = SshSudo "bash /home/edgelab/pg_clean3.sh"
        $r3.Lines | ForEach-Object { Log $_; $_ | Out-File -FilePath (Join-Path $evPg "PG_limpieza_salida.txt") -Append -Encoding utf8 }
        $v3 = ($r3.Lines -join "`n")
        if ($v3 -notmatch "sin_paquetes_postgres_ni_libpq" -or $v3 -notmatch "puerto_5432_libre") { Abortar "La verificacion de la limpieza de PostgreSQL no es limpia." }
        PiCmd "rm -f ~/pg_clean3.sh" | Out-Null
        Log "ok: PostgreSQL limpio"
    }

    # ======================= CIERRE =======================
    Log "`n== $(Get-Date -Format o) Resumen de corridas =="
    python scripts\analysis\resumen_corridas.py 2>&1 | ForEach-Object { Log "$_" }
    Log "`n##### $(Get-Date -Format o) EXPERIMENTO COMPLETO TERMINADO. Registro: $master #####"
    Log "Siguiente: git status, revisar results/ y documentar en DEV-004 que estas celdas vienen de otra sesion (motores reinstalados)."
}
finally {
    $script:pw = ""
    CerrarTuneles
    NoDormir $false
}
