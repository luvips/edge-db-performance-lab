"""Telemetría externa: lanza scripts/telemetry.sh por SSH y resume el CSV resultante.

Valores no medidos -> vacío + motivo en `na_reasons` (R-046). Frecuencia media = media de las muestras de reloj.
CPU % = 100*(1 - Δ(idle+iowait)/Δtotal) entre muestras consecutivas (global, 0-100). I/O en bytes = Δsectores*512.
"""
from __future__ import annotations

import csv
import io
import subprocess
from pathlib import Path

from . import ssh

_CPU = ["cpu_user", "cpu_nice", "cpu_system", "cpu_idle", "cpu_iowait", "cpu_irq", "cpu_softirq", "cpu_steal"]


def parse_header(text: str) -> dict:
    out = {}
    for ln in text.splitlines():
        if ln.startswith("# start_utc="):
            out.update(kv.split("=", 1) for kv in ln[2:].split() if "=" in kv)
        elif ln.startswith("# end_utc="):
            for kv in ln[2:].split():
                if kv.startswith("boot_id="):
                    out["end_boot_id"] = kv.split("=", 1)[1]
    return out


def load(path: Path) -> tuple[dict, list[dict]]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    body = "\n".join(l for l in text.split("\n") if l and not l.startswith("#"))
    return parse_header(text), list(csv.DictReader(io.StringIO(body)))


def _f(x):
    return float(x) if x not in ("", None) else None


def summarize(path: Path) -> tuple[dict, dict]:
    """Devuelve (campos del CSV de corridas, motivos de ausencia)."""
    hdr, rows = load(path)
    na, res = {}, {}
    if not rows:
        return {}, {"telemetry": "sin muestras"}
    res["os_version"] = hdr.get("os", "").replace("_", " ")
    res["kernel_version"] = hdr.get("kernel", "")
    res["boot_id"] = hdr.get("boot_id", "")
    end = hdr.get("end_boot_id")
    res["rebooted"] = "" if end is None else str(end != hdr.get("boot_id")).lower()
    if end is None:
        na["rebooted"] = "sin línea final (telemetría truncada)"
    temps = [t for t in (_f(r["temp_c"]) for r in rows) if t is not None]
    res["temperature_max_c"] = max(temps) if temps else ""
    if not temps:
        na["temperature_max_c"] = "vcgencmd sin datos"
    fr = [x for x in (_f(r["arm_clock_hz"]) for r in rows) if x is not None]
    res["cpu_frequency_mean_mhz"] = round(sum(fr) / len(fr) / 1e6, 3) if fr else ""
    if not fr:
        na["cpu_frequency_mean_mhz"] = "vcgencmd sin datos"
    ma = [x for x in (_f(r["mem_available_kb"]) for r in rows) if x is not None]
    res["available_memory_min_mb"] = round(min(ma) / 1024, 3) if ma else ""
    rss = [x for x in (_f(r["engine_rss_kb"]) for r in rows) if x is not None]
    res["rss_max_mb"] = round(max(rss) / 1024, 3) if rss else ""
    if not rss:
        na["rss_max_mb"] = "proceso del motor no indicado"
    th = [r["throttled"] for r in rows if r["throttled"]]
    if th:
        flags = 0
        for v in th:
            flags |= int(v, 16)
        res["throttling_flags"] = f"first={th[0]};last={th[-1]};or={flags:#x}"
    else:
        res["throttling_flags"] = ""
        na["throttling_flags"] = "vcgencmd sin datos"
    cpu = []
    for a, b in zip(rows, rows[1:]):
        try:
            x, y = [int(a[k]) for k in _CPU], [int(b[k]) for k in _CPU]
        except ValueError:
            continue
        tot, idle = sum(y) - sum(x), (y[3] + y[4]) - (x[3] + x[4])
        if tot > 0:
            cpu.append(100.0 * (1 - idle / tot))
    res["cpu_percent_mean"] = round(sum(cpu) / len(cpu), 3) if cpu else ""
    res["cpu_percent_max"] = round(max(cpu), 3) if cpu else ""
    if not cpu:
        na["cpu_percent_mean"] = na["cpu_percent_max"] = "contadores no disponibles"
    try:
        res["io_read_bytes"] = (int(rows[-1]["io_read_sectors"]) - int(rows[0]["io_read_sectors"])) * 512
        res["io_write_bytes"] = (int(rows[-1]["io_write_sectors"]) - int(rows[0]["io_write_sectors"])) * 512
    except ValueError:
        res["io_read_bytes"] = res["io_write_bytes"] = ""
        na["io_read_bytes"] = na["io_write_bytes"] = "mmcblk0 no encontrado en /proc/diskstats"
    return res, na


def read_samples(path: Path) -> list[dict]:
    """Todas las muestras completas del archivo en curso (ignora la última línea si está cortada)."""
    try:
        lines = path.read_bytes().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return []
    hdr = next((i for i, l in enumerate(lines) if l.startswith("seq,")), None)
    if hdr is None:
        return []
    cols = lines[hdr].split(",")
    out = []
    for ln in lines[hdr + 1:]:
        vals = ln.split(",")
        if ln and not ln.startswith("#") and len(vals) == len(cols):
            out.append(dict(zip(cols, vals)))
    return out


def latest_sample(path: Path) -> dict | None:
    s = read_samples(path)
    return s[-1] if s else None


class Collector:
    """Proceso SSH de telemetría con stdout dirigido a un archivo exclusivo."""

    def __init__(self, target: ssh.Target, script: Path, out: Path, duration_s: int, engine_proc: str):
        self.target, self.script, self.out, self.duration_s, self.engine_proc = target, script, out, duration_s, engine_proc
        self.proc: subprocess.Popen | None = None

    def start(self) -> None:
        self.out.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.out, "xb")
        self.proc = subprocess.Popen(ssh.ssh_cmd(self.target, f"bash -s -- {int(self.duration_s)} {self.engine_proc}"),
                                     stdin=subprocess.PIPE, stdout=self._f)
        self.proc.stdin.write(ssh.normalize_script(self.script.read_bytes()))
        self.proc.stdin.close()

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self._f.close()
