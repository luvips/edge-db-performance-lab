"""Percentiles y ventana de medición (R-052, R-053)."""
from __future__ import annotations

import math
from dataclasses import dataclass


def percentile(sorted_values: list[float], p: float) -> float | None:
    """Interpolación lineal entre rangos (equivale a numpy 'linear'). Sobre las observaciones de UNA corrida; nunca se promedian percentiles."""
    n = len(sorted_values)
    if n == 0:
        return None
    k = (n - 1) * p / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


@dataclass(frozen=True)
class Op:
    idx: int
    client: int
    phase: str      # warmup | measure | cooldown
    start_ns: int
    end_ns: int
    ok: bool
    rows: int
    error: str = ""


def summarize_window(ops: list[Op], window_start_ns: int, window_end_ns: int) -> dict:
    """Una operación cuenta en la ventana si empieza y termina dentro de ella. Las que cruzan el límite se conservan
    (operations.csv) pero no entran en QPS ni percentiles. error_count = fallos iniciados dentro de la ventana."""
    dur_s = (window_end_ns - window_start_ns) / 1e9
    inside = [o for o in ops if o.start_ns >= window_start_ns and o.end_ns <= window_end_ns]
    good = [o for o in inside if o.ok]
    lat = sorted((o.end_ns - o.start_ns) / 1e6 for o in good)
    errors = sum(1 for o in ops if not o.ok and window_start_ns <= o.start_ns < window_end_ns)
    return {"window_s": dur_s, "ops_in_window": len(good), "ops_total": len(ops),
            "throughput_qps": (len(good) / dur_s) if dur_s > 0 else None,
            "latency_p50_ms": percentile(lat, 50), "latency_p95_ms": percentile(lat, 95),
            "latency_p99_ms": percentile(lat, 99), "error_count": errors}


def in_window_flag(o: Op, ws: int, we: int) -> bool:
    return o.start_ns >= ws and o.end_ns <= we
