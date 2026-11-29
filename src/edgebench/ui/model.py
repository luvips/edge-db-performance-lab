"""Logica de EdgeScope sin interfaz grafica (probable en pruebas). Solo LEE telemetria; no inventa valores.

Reglas: un valor ausente se devuelve como None (la ventana lo muestra como '--'); la frescura se mide con el reloj
local (time.monotonic) desde que llego la ultima muestra NUEVA, no comparando marcas de tiempo del laptop con las de
la Pi (sus relojes pueden diferir). Nada aqui escribe archivos ni modifica los CSV originales.
"""
from __future__ import annotations

import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

from .. import ssh, telemetry

_CPU = telemetry._CPU
FLAGS_NOW = {0: "bajo voltaje de entrada", 1: "frecuencia limitada", 2: "limitacion activa (throttled)", 3: "limite termico suave"}
FLAGS_HIST = {16: "bajo voltaje (historico)", 17: "frecuencia limitada (historico)", 18: "limitacion (historico)", 19: "limite termico (historico)"}
NOTE_5V = "La Zero no mide la entrada de 5 V: 'sin bits' NO prueba que la alimentacion sea suficiente."


def _f(x):
    try:
        return float(x) if x not in ("", None) else None
    except (TypeError, ValueError):
        return None


def decode_throttled(v: int | None) -> dict:
    """Bits de get_throttled. 'now' = bits 0-3 (la regla de parada del runner); 'history' = bits 16-19 (desde el arranque)."""
    if v is None:
        return {"now": None, "history": None}
    return {"now": [t for b, t in FLAGS_NOW.items() if v >> b & 1], "history": [t for b, t in FLAGS_HIST.items() if v >> b & 1]}


@dataclass(frozen=True)
class Snapshot:
    seq: int
    utc: str
    uptime_s: float | None
    temp_c: float | None
    clock_mhz: float | None
    throttled: int | None
    mem_available_mb: float | None
    cpu_pct: float | None
    io_read_kbs: float | None
    io_write_kbs: float | None
    engine: str


def _cpu_pct(a: dict, b: dict) -> float | None:
    try:
        x, y = [int(a[k]) for k in _CPU], [int(b[k]) for k in _CPU]
    except (KeyError, ValueError):
        return None
    tot, idle = sum(y) - sum(x), (y[3] + y[4]) - (x[3] + x[4])
    return 100.0 * (1 - idle / tot) if tot > 0 else None


def _io_kbs(a: dict, b: dict, col: str) -> float | None:
    try:
        d = int(b[col]) - int(a[col])
        dt = float(b["uptime_s"]) - float(a["uptime_s"])
    except (KeyError, ValueError):
        return None
    return d * 512 / 1024 / dt if d >= 0 and dt > 0 else None


def _engine(rss: str | None) -> str:
    v = _f(rss)
    if v is None:
        return "no indicado"
    return "sin proceso del motor" if v <= 0 else f"activo ({v / 1024:.0f} MB RSS)"


def snapshot(rows: list[dict]) -> Snapshot | None:
    if not rows:
        return None
    b = rows[-1]
    a = rows[-2] if len(rows) > 1 else None
    th = None
    try:
        th = int(b.get("throttled", ""), 16)
    except ValueError:
        pass
    clk, mem = _f(b.get("arm_clock_hz")), _f(b.get("mem_available_kb"))
    try:
        seq = int(b["seq"])
    except (KeyError, ValueError):
        return None
    return Snapshot(seq=seq, utc=b.get("utc", ""), uptime_s=_f(b.get("uptime_s")), temp_c=_f(b.get("temp_c")),
                    clock_mhz=None if clk is None else clk / 1e6, throttled=th,
                    mem_available_mb=None if mem is None else mem / 1024,
                    cpu_pct=_cpu_pct(a, b) if a else None,
                    io_read_kbs=_io_kbs(a, b, "io_read_sectors") if a else None,
                    io_write_kbs=_io_kbs(a, b, "io_write_sectors") if a else None,
                    engine=_engine(b.get("engine_rss_kb")))


def history(rows: list[dict], key: str = "temp_c", n: int = 60) -> list[float | None]:
    return [_f(r.get(key)) for r in rows[-n:]]


def rebooted(rows: list[dict]) -> bool:
    """True si el uptime de la ultima muestra es MENOR que el de la anterior (la Pi se reinicio)."""
    if len(rows) < 2:
        return False
    a, b = _f(rows[-2].get("uptime_s")), _f(rows[-1].get("uptime_s"))
    return a is not None and b is not None and b < a


class Freshness:
    """Edad desde la ultima muestra NUEVA, con reloj monotono local. Antes de la primera muestra la edad es None."""

    def __init__(self):
        self._key, self._t = None, None

    def update(self, key, now: float) -> None:
        if key is not None and key != self._key:
            self._key, self._t = key, now

    def age(self, now: float) -> float | None:
        return None if self._t is None else now - self._t


class FileSource:
    """Lee un CSV local que ya se esta escribiendo (cero carga extra en la Pi)."""

    def __init__(self, path: Path):
        self.path, self.error = Path(path), None

    def rows(self) -> list[dict]:
        return telemetry.read_samples(self.path)

    def stop(self) -> None:
        pass


class LiveSource:
    """Flujo SSH propio de telemetry.sh, SOLO en memoria (no escribe CSV). No usar durante una corrida oficial."""

    def __init__(self, target: ssh.Target, script: Path, duration_s: int = 3600, proc: str = "", max_rows: int = 3600):
        self.error, self._rows, self._lock, self._cols, self._max = None, [], threading.Lock(), None, max_rows
        cmd = ssh.ssh_cmd(target, f"bash -s -- {int(duration_s)} {proc}")
        cmd[1:1] = ["-o", "BatchMode=yes"]
        self._p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self._p.stdin.write(ssh.normalize_script(Path(script).read_bytes()))
        self._p.stdin.close()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for raw in self._p.stdout:
            ln = raw.decode("utf-8", errors="replace").strip().lstrip("﻿")
            if ln.startswith("seq,"):
                self._cols = ln.split(",")
            elif ln and not ln.startswith("#") and self._cols:
                v = ln.split(",")
                if len(v) == len(self._cols):
                    with self._lock:
                        self._rows.append(dict(zip(self._cols, v)))
                        del self._rows[:-self._max]
        rc = self._p.wait()
        if rc not in (0, None) and not self._rows:
            self.error = f"ssh termino con codigo {rc} (sin clave SSH configurada, Pi apagada o sin red)"
        elif rc not in (0, None):
            self.error = f"la conexion SSH se cerro (codigo {rc})"

    def rows(self) -> list[dict]:
        with self._lock:
            return list(self._rows)

    def stop(self) -> None:
        if self._p.poll() is None:
            self._p.terminate()
