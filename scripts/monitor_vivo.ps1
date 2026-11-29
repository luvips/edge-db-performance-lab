# Vista en vivo LIGERA (1 linea por segundo) de un CSV de telemetria que YA se esta escribiendo en el PC.
# No abre ninguna conexion a la Pi ni la carga: solo lee el archivo local. No guarda nada. Ctrl+C para salir.
# Uso: powershell -ExecutionPolicy Bypass -File .\scripts\monitor_vivo.ps1 -Path results\raw\g0\B-002_idle_baseline.csv [-TempAviso 65]
# Columnas esperadas (formato de telemetry.sh): seq,utc,uptime_s,temp_c,arm_clock_hz,throttled,mem_available_kb,cpu_*,...
# Solo marca en rojo cuando se activan los bits de limitacion ACTUAL (throttled & 0xF), la misma regla de parada del runner.
# -TempAviso es opcional y solo colorea: NO es el limite del experimento (max_temp_c lo define la estudiante).
param([Parameter(Mandatory=$true)][string]$Path, [double]$TempAviso = 0, [int]$RefrescoSegundos = 1)
if (-not (Test-Path $Path)) { Write-Host "No existe: $Path"; exit 1 }
$hdr = $null
foreach ($l in (Get-Content $Path -TotalCount 5)) { if ($l -like "seq,*") { $hdr = $l.TrimStart([char]0xFEFF).Split(","); break } }
if (-not $hdr) { Write-Host "No encuentro la cabecera seq,... en $Path"; exit 1 }
$ix = @{}; for ($i = 0; $i -lt $hdr.Count; $i++) { $ix[$hdr[$i]] = $i }
foreach ($c in @("temp_c","arm_clock_hz","throttled","mem_available_kb","cpu_user","cpu_idle")) { if (-not $ix.ContainsKey($c)) { Write-Host "Falta la columna $c"; exit 1 } }
function Cpu($r) { $s = 0.0; for ($k = $ix["cpu_user"]; $k -le $ix["cpu_steal"]; $k++) { $s += [double]$r[$k] }; $idle = [double]$r[$ix["cpu_idle"]] + [double]$r[$ix["cpu_iowait"]]; return @($s, $idle) }
$prev = $null; $ultimo = -1
Write-Host "Leyendo $Path (Ctrl+C para salir)"
while ($true) {
  $rows = @(Get-Content $Path -Tail 3 | Where-Object { $_ -match '^\d+,' })
  if ($rows.Count -gt 0) {
    $r = $rows[-1].Split(",")
    $seq = [int]$r[$ix["seq"]]
    if ($seq -ne $ultimo) {
      $ultimo = $seq
      $cur = Cpu $r; $busy = "  n/d"
      if ($prev) { $dt = $cur[0] - $prev[0]; if ($dt -gt 0) { $busy = "{0,5:N1}" -f (100 * (1 - (($cur[1] - $prev[1]) / $dt))) } }
      $prev = $cur
      $th = $r[$ix["throttled"]]; $thv = 0; try { $thv = [Convert]::ToInt32($th.Replace("0x",""), 16) } catch { }
      $temp = [double]$r[$ix["temp_c"]]; $mhz = [double]$r[$ix["arm_clock_hz"]] / 1e6; $mem = [double]$r[$ix["mem_available_kb"]] / 1024
      $linea = "{0,5} {1} temp={2,5:N1}C clk={3,5:N0}MHz cpu={4}% mem={5,4:N0}MB thr={6}" -f $seq, $r[$ix["utc"]].Substring(11, 8), $temp, $mhz, $busy, $mem, $th
      if (($thv -band 0xF) -ne 0) { Write-Host ($linea + "  <<< LIMITACION ACTUAL") -ForegroundColor Red }
      elseif ($TempAviso -gt 0 -and $temp -ge $TempAviso) { Write-Host $linea -ForegroundColor Yellow }
      else { Write-Host $linea }
    }
  }
  Start-Sleep -Seconds $RefrescoSegundos
}
