"""Monitor de condiciones de parada durante una corrida (R-038, R-039).

Lee la última muestra de telemetría cada `poll_s`. Detiene la corrida si: temperatura >= límite, bajo voltaje ACTUAL
(bit 0 de get_throttled; los bits históricos no se usan para parar), o la telemetría deja de avanzar (pérdida de conexión).
Los límites los define la persona; sin límites no se inicia ninguna corrida (ver experiment.require_limits).
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from pathlib import Path

from . import telemetry


@dataclass(frozen=True)
class Limits:
    max_temp_c: float
    stale_after_s: float
    abort_on_undervoltage: bool = True


def check_sample(s: dict | None, lim: Limits, *, age_s: float | None = None) -> str:
    """Devuelve el motivo de parada o '' si todo está dentro de los límites."""
    if s is None:
        return (f"telemetría sin avance durante {age_s:.0f} s" if age_s is not None and age_s > lim.stale_after_s else "")
    try:
        if s["temp_c"] and float(s["temp_c"]) >= lim.max_temp_c:
            return f"temperatura {s['temp_c']} C >= {lim.max_temp_c} C"
        if lim.abort_on_undervoltage and s["throttled"] and int(s["throttled"], 16) & 0x1:
            return f"bajo voltaje actual (throttled={s['throttled']})"
    except (KeyError, ValueError):
        return "muestra de telemetría ilegible"
    if age_s is not None and age_s > lim.stale_after_s:
        return f"telemetría sin avance durante {age_s:.0f} s"
    return ""


class Monitor(threading.Thread):
    """Revisa TODAS las muestras nuevas en cada sondeo (con muestreo 1 Hz y sondeo cada 2 s, mirar solo la última
    se saltaría picos). Si no llegan muestras nuevas durante `stale_after_s`, se considera pérdida de telemetría."""

    def __init__(self, path: Path, lim: Limits, stop: threading.Event, poll_s: float = 2.0):
        super().__init__(daemon=True)
        self.path, self.lim, self.stop_event, self.poll_s = path, lim, stop, poll_s
        self.reason = ""
        self._done = threading.Event()
        self._seen, self._last_change = 0, time.monotonic()

    def run(self) -> None:
        while not self._done.wait(self.poll_s):
            samples = telemetry.read_samples(self.path)
            new, self._seen = samples[self._seen:], len(samples)
            if new:
                self._last_change = time.monotonic()
            r = ""
            for s in new:
                r = check_sample(s, self.lim)
                if r:
                    break
            r = r or check_sample(None, self.lim, age_s=time.monotonic() - self._last_change)
            if r:
                self.reason = r
                self.stop_event.set()
                return

    def finish(self) -> None:
        self._done.set()
