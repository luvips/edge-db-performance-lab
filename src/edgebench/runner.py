"""Carga cerrada de N clientes (cada uno envía una consulta nueva al terminar la anterior; R-016, R-052).

Fases: warm-up -> medición -> cooldown. Reloj monotónico (time.monotonic_ns). Cada cliente tiene su propia conexión.
La latencia es de extremo a extremo hasta consumir el resultado completo (el adaptador devuelve las filas).
Al terminar la ventana no se lanzan consultas nuevas; las que siguen en vuelo se esperan y, si cruzan el límite,
quedan registradas pero fuera de QPS y percentiles (ver stats.summarize_window).
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable

from .stats import Op


@dataclass(frozen=True)
class RunConfig:
    clients: int
    warmup_s: float
    measure_s: float
    cooldown_s: float


@dataclass
class LoopResult:
    ops: list[Op]
    window_start_ns: int
    window_end_ns: int
    first_results: list          # primer resultado exitoso de cada cliente (para validar)
    stopped_early: str = ""      # motivo si el monitor de seguridad detuvo la corrida


def run_closed_loop(engine_factory: Callable, query: Callable, cfg: RunConfig, *, stop: threading.Event | None = None,
                    stop_reason: Callable[[], str] | None = None,
                    clock=time.monotonic_ns, sleep=time.sleep) -> LoopResult:
    """engine_factory() -> motor conectado; query(engine) -> filas (resultado completo)."""
    stop = stop or threading.Event()
    phase = {"v": "warmup"}
    lock, ops, firsts, counter = threading.Lock(), [], [], [0]
    ready = threading.Barrier(cfg.clients + 1)

    def client(cid: int):
        eng = None
        try:
            eng = engine_factory()
        except Exception as e:  # conexión fallida: se registra como operación fallida
            with lock:
                ops.append(Op(counter[0], cid, "warmup", clock(), clock(), False, 0, f"connect: {type(e).__name__}: {e}"[:200]))
                counter[0] += 1
        try:
            ready.wait(60)
        except threading.BrokenBarrierError:
            return
        got_first = False
        while eng is not None and phase["v"] != "done" and not stop.is_set():
            ph, t0 = phase["v"], clock()
            try:
                rows = query(eng)
                ok, n, err = True, len(rows), ""
            except Exception as e:
                rows, ok, n, err = None, False, 0, f"{type(e).__name__}: {e}"[:200]
            t1 = clock()
            with lock:
                ops.append(Op(counter[0], cid, ph, t0, t1, ok, n, err))
                counter[0] += 1
                if ok and not got_first:
                    firsts.append(rows)
                    got_first = True
        if eng is not None:
            try:
                eng.close()
            except Exception:
                pass

    threads = [threading.Thread(target=client, args=(i,), daemon=True) for i in range(cfg.clients)]
    for t in threads:
        t.start()
    try:
        ready.wait(60)
    except threading.BrokenBarrierError:
        pass
    reason = ""

    def wait(seconds: float) -> bool:
        end = clock() + int(seconds * 1e9)
        while clock() < end:
            if stop.is_set():
                return False
            sleep(min(0.05, max(0.0, (end - clock()) / 1e9)))
        return True

    ws = we = clock()
    if wait(cfg.warmup_s):
        phase["v"] = "measure"
        ws = clock()
        completed = wait(cfg.measure_s)
        we = clock()
        phase["v"] = "cooldown"
        if completed:
            wait(cfg.cooldown_s)
    else:
        ws = we = clock()
    phase["v"] = "done"
    for t in threads:
        t.join(120)
    if stop.is_set():
        reason = stop_reason() if stop_reason else "detenido"
    return LoopResult(sorted(ops, key=lambda o: o.idx), ws, we, firsts, reason)
