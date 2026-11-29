"""Una corrida completa (R-037): condición inicial -> telemetría externa -> warm-up -> medición -> cooldown ->
validación -> respaldo de evidencia. Todo intento deja registro (completed / interrupted / failed), nunca se oculta (R-009).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import threading
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable

from . import __version__, evidence, safety, schema, ssh, stats, telemetry
from .runner import LoopResult, RunConfig, run_closed_loop
from .queries import Q2Params


class ConfigError(ValueError):
    pass


def require_limits(cfg: dict) -> tuple[RunConfig, safety.Limits]:
    """Ninguna corrida empieza sin duraciones y límites definidos por la persona (R-036, R-038). No hay valores por defecto."""
    run, lim = cfg.get("run", {}), cfg.get("limits", {})
    missing = [f"run.{k}" for k in ("clients", "warmup_s", "measure_s", "cooldown_s") if run.get(k) is None]
    missing += [f"limits.{k}" for k in ("max_temp_c", "stale_after_s") if lim.get(k) is None]
    if missing:
        raise ConfigError("faltan valores definidos por el piloto/la persona: " + ", ".join(missing))
    return (RunConfig(int(run["clients"]), float(run["warmup_s"]), float(run["measure_s"]), float(run["cooldown_s"])),
            safety.Limits(float(lim["max_temp_c"]), float(lim["stale_after_s"]), bool(lim.get("abort_on_undervoltage", True))))


@dataclass
class RunSpec:
    engine_label: str
    engine_version: str
    engine_proc: str
    query_id: str
    q2: Q2Params
    document_count: int
    dataset_id: str
    dataset_hash: str
    concurrency: int
    run_number: int
    device_id: str
    thermal_condition: str = "no_heatsink"


def oom_count(target: ssh.Target, since_utc: str) -> tuple[int | None, str]:
    try:
        rc, out = ssh.run_command(target, f"journalctl -k --no-pager --since '{since_utc}' 2>/dev/null | grep -ciE 'out of memory|oom-kill|killed process'", timeout=60)
        return (int(out.strip()), "") if out.strip().isdigit() else (None, "journalctl sin salida numérica")
    except Exception as e:
        return None, f"no se pudo consultar el journal: {e}"


def _wait_first_sample(path: Path, timeout_s: float = 25.0) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if telemetry.latest_sample(path):
            return True
        time.sleep(0.5)
    return False


def execute_run(spec: RunSpec, cfg: RunConfig, lim: safety.Limits, *, engine_factory: Callable, query: Callable,
                validator: Callable, target: ssh.Target, repo: Path, raw_dir: Path,
                collector_cls=telemetry.Collector, oom=oom_count, monitor_poll_s: float = 2.0, settle_s: float = 2.0) -> dict:
    start = dt.datetime.now(dt.timezone.utc)
    run_id = f"{spec.engine_label}-{spec.query_id}-{spec.document_count}-c{spec.concurrency}-r{spec.run_number}-{evidence.utc_stamp()}"
    rundir = raw_dir / "runs" / run_id
    rundir.mkdir(parents=True)  # sin exist_ok: nunca reutiliza una corrida (R-044)
    tele_path = rundir / "telemetry.csv"
    col = collector_cls(target, repo / "scripts" / "telemetry.sh", tele_path, int(cfg.warmup_s + cfg.measure_s + cfg.cooldown_s + 40), spec.engine_proc)
    stop, status, reason, loop = threading.Event(), "completed", "", None
    mon = safety.Monitor(tele_path, lim, stop, monitor_poll_s)
    try:
        col.start()
        if not _wait_first_sample(tele_path):
            raise RuntimeError("la telemetría externa no entregó muestras (no se inicia la carga)")
        mon.start()
        loop = run_closed_loop(engine_factory, query, cfg, stop=stop, stop_reason=lambda: mon.reason)
        if loop.stopped_early:
            status, reason = "interrupted", loop.stopped_early
        time.sleep(settle_s)  # deja entrar las últimas muestras
    except Exception as e:
        status, reason = "failed", f"{type(e).__name__}: {e}"
    finally:
        mon.finish()
        col.stop()
    end = dt.datetime.now(dt.timezone.utc)

    row = {c: "" for c in schema.ALL_RUN_COLUMNS}
    na: dict[str, str] = {}
    ops = loop.ops if loop else []
    if loop:
        row.update({k: ("" if v is None else v) for k, v in stats.summarize_window(ops, loop.window_start_ns, loop.window_end_ns).items()})
        if row["latency_p99_ms"] == "":
            na["latency_p50_ms"] = na["latency_p95_ms"] = na["latency_p99_ms"] = "sin operaciones exitosas en la ventana"
        n_ok = len([o for o in ops if o.ok])
        if n_ok < 100:
            na["latency_p99_ms_nota"] = f"P99 poco fiable: {n_ok} operaciones exitosas"
        pass_all = loop.first_results and all(validator(r) for r in loop.first_results)
        row["result_validation"] = "pass" if pass_all else ("fail" if loop.first_results else "not_run")
        with open(rundir / "operations.csv", "x", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(schema.OPERATION_COLUMNS)
            for o in ops:
                w.writerow([o.idx, o.client, o.phase, o.start_ns, o.end_ns, f"{(o.end_ns - o.start_ns) / 1e6:.3f}", int(o.ok), o.rows,
                            int(stats.in_window_flag(o, loop.window_start_ns, loop.window_end_ns)), o.error])
    else:
        row["result_validation"] = "not_run"
        na["throughput_qps"] = "la carga no se ejecutó"
    try:
        tele, tna = telemetry.summarize(tele_path)
        row.update(tele)
        na.update(tna)
    except Exception as e:
        na["telemetry"] = f"no se pudo resumir: {e}"
    n_oom, why = oom(target, start.strftime("%Y-%m-%d %H:%M:%S UTC"))
    row["oom_killed"] = "" if n_oom is None else str(n_oom > 0).lower()
    if n_oom is None:
        na["oom_killed"] = why
    for k in ("power_w_mean", "energy_wh", "energy_j_per_1000_docs"):
        na[k] = "sin medidor de potencia validado (R-049)"
    effective = {"spec": asdict(spec), "run_config": asdict(cfg), "limits": asdict(lim), "edgebench_version": __version__}
    (rundir / "run.json").write_text(json.dumps(effective, indent=2, default=str), encoding="utf-8")
    row.update({"run_id": run_id, "timestamp_start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "device_id": spec.device_id,
                "thermal_condition": spec.thermal_condition, "engine": spec.engine_label, "engine_version": spec.engine_version,
                "dataset_id": spec.dataset_id, "dataset_hash": spec.dataset_hash, "document_count": spec.document_count,
                "query_id": spec.query_id, "concurrency": spec.concurrency, "run_number": spec.run_number, "status": status,
                "status_reason": reason, "config_hash": hashlib.sha256(json.dumps(effective, sort_keys=True, default=str).encode()).hexdigest(),
                "git_commit": evidence.git_commit(repo), "na_reasons": json.dumps(na, ensure_ascii=False)})
    runs = raw_dir / "runs.csv"
    new = not runs.exists()
    with open(runs, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=schema.ALL_RUN_COLUMNS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row
